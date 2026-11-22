from typing import Optional, List

if __package__:
    from ..modelo.error_lexico import ErrorLexico
    from ..modelo.simbolos import Simbolos
    from ..modelo.token import Token
    from ..tablas.tabla_palabras_reservadas import TablaPalabrasReservadas
    from .AFD_analex import EspecificacionAFD, AFDNumeros, AFDOperadores
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from anaLEX.modelo.error_lexico import ErrorLexico
    from anaLEX.modelo.simbolos import Simbolos
    from anaLEX.modelo.token import Token
    from anaLEX.tablas.tabla_palabras_reservadas import TablaPalabrasReservadas
    from anaLEX.motor.AFD_analex import EspecificacionAFD, AFDNumeros, AFDOperadores


class Lexer:
    """Analizador léxico para un subconjunto de Java."""

    OPERADORES_INICIALES = set("+-*/%=<>!&|^~:?.(){}[];,@")
    HEX = "0123456789abcdefABCDEF"

    # Escapes simples válidos en Java
    ESCAPES_SIMPLES = "btnfrs\"'\\"

    def __init__(self, fuente: str = ""):
        # --- Atributos pedidos en la especificación ---
        self.fuente: str = fuente
        self.linea: int = 1
        self.columna: int = 1
        self.tablaPalabrasReservadas = TablaPalabrasReservadas()
        self.strActual: str = ""          # lexema que se está armando
        self.carSiguiente: Optional[str] = None  # carácter aún no consumido
        self.tablaTokens: List[Token] = []
        self.tablaErrores: List[ErrorLexico] = []

        # --- Auxiliares ---
        self.tablaSimbolos: List[Simbolos] = []
        self.pos: int = 0
        self._eof_emitido: bool = False

        self._afd_id = EspecificacionAFD()
        self._afd_num = AFDNumeros()
        self._afd_op = AFDOperadores()

        self._reiniciar()

    # ------------------------------------------------------------------
    # Control del cursor
    # ------------------------------------------------------------------

    def _reiniciar(self):
        """Deja el lexer listo para recorrer self.fuente desde el inicio."""
        self.pos = 0
        self.linea = 1
        self.columna = 1
        self.strActual = ""
        self.carSiguiente = self.fuente[0] if self.fuente else None
        self.tablaTokens = []
        self.tablaErrores = []
        self.tablaSimbolos = []
        self._eof_emitido = False

    def sigCaracter(self) -> Optional[str]:
        """
        Consume carSiguiente, lo agrega a strActual, actualiza línea/columna
        y deja en carSiguiente el carácter que sigue. Devuelve el consumido.
        """
        if self.carSiguiente is None:
            return None

        c = self.carSiguiente
        self.pos += 1
        if c == "\n":
            self.linea += 1
            self.columna = 1
        else:
            self.columna += 1

        self.carSiguiente = self.fuente[self.pos] if self.pos < len(self.fuente) else None
        self.strActual += c
        return c

    def _ojear(self, k: int = 1) -> Optional[str]:
        """Mira k caracteres más allá de carSiguiente sin consumir nada."""
        j = self.pos + k
        return self.fuente[j] if j < len(self.fuente) else None

    def _marcar(self):
        """Fotografía del estado del cursor (para el backtracking del AFD)."""
        return (self.pos, self.linea, self.columna, self.strActual)

    def _restaurar(self, marca):
        self.pos, self.linea, self.columna, self.strActual = marca
        self.carSiguiente = self.fuente[self.pos] if self.pos < len(self.fuente) else None

    # ------------------------------------------------------------------
    # omitirEspaciosYComent
    # ------------------------------------------------------------------

    def omitirEspaciosYComent(self):
        """
        Salta espacios, tabuladores, saltos de línea y comentarios
        (de línea y de bloque). Reporta comentarios de bloque sin cerrar.
        """
        while self.carSiguiente is not None:
            c = self.carSiguiente

            if c.isspace():
                self.sigCaracter()
                continue

            if c == "/" and self._ojear(1) == "/":
                while self.carSiguiente is not None and self.carSiguiente != "\n":
                    self.sigCaracter()
                continue

            if c == "/" and self._ojear(1) == "*":
                linea_i, columna_i = self.linea, self.columna
                self.sigCaracter()  # "/"
                self.sigCaracter()  # "*"
                cerrado = False
                while self.carSiguiente is not None:
                    if self.carSiguiente == "*" and self._ojear(1) == "/":
                        self.sigCaracter()
                        self.sigCaracter()
                        cerrado = True
                        break
                    self.sigCaracter()
                if not cerrado:
                    self._error("Comentario de bloque sin cerrar", "/*", linea_i, columna_i)
                continue

            break  # no es espacio ni comentario: aquí empieza un token

    # ------------------------------------------------------------------
    # obtenerSigToken
    # ------------------------------------------------------------------

    def obtenerSigToken(self) -> Token:
        """
        Devuelve el siguiente token del fuente. Si encuentra un error léxico
        lo registra en tablaErrores y sigue buscando, de modo que este método
        siempre entrega un Token válido (o el token EOF al terminar).
        """
        while True:
            self.omitirEspaciosYComent()

            if self.carSiguiente is None:
                self._eof_emitido = True
                return Token("EOF", "", self.pos, self.linea, self.columna)

            self.strActual = ""
            c = self.carSiguiente
            pos_i, linea_i, columna_i = self.pos, self.linea, self.columna
            sig = self._ojear(1)

            if c.isdigit() or (c == "." and sig is not None and sig.isdigit()):
                token = self._token_numero(pos_i, linea_i, columna_i)
            elif c == '"':
                token = self._token_cadena(pos_i, linea_i, columna_i)
            elif c == "'":
                token = self._token_caracter(pos_i, linea_i, columna_i)
            elif c.isalpha() or c in "_$":
                token = self._token_identificador(pos_i, linea_i, columna_i)
            elif c in self.OPERADORES_INICIALES:
                token = self._token_operador(pos_i, linea_i, columna_i)
            else:
                self.sigCaracter()
                self._error("Carácter inválido", c, linea_i, columna_i)
                token = None

            if token is not None:
                return token

    # ------------------------------------------------------------------
    # lexerFuente
    # ------------------------------------------------------------------

    def lexerFuente(self, fuente: Optional[str] = None) -> List[Token]:
        """
        Recorre todo el fuente llamando a obtenerSigToken() hasta EOF
        y llena tablaTokens, tablaErrores y tablaSimbolos.
        """
        if fuente is not None:
            self.fuente = fuente
        self._reiniciar()

        while not self._eof_emitido:
            self.tablaTokens.append(self.obtenerSigToken())

        return self.tablaTokens

    # ------------------------------------------------------------------
    # Motor genérico de AFD (máxima coincidencia con retroceso)
    # ------------------------------------------------------------------

    def _recorrer_afd(self, afd) -> Optional[int]:
        """
        Avanza por el AFD mientras haya transición válida, recordando el
        último estado de aceptación. Al terminar deja el cursor justo
        después del lexema aceptado más largo. Devuelve ese estado, o None
        si nunca se llegó a aceptación.
        """
        estado = 0
        ultimo_aceptado = None
        marca_aceptada = None

        while self.carSiguiente is not None:
            categoria = afd.categoria_valida(estado, self.carSiguiente)
            if categoria is None:
                break
            estado = afd.transiciones[estado][categoria]
            self.sigCaracter()
            if estado in afd.estados_aceptacion:
                ultimo_aceptado = estado
                marca_aceptada = self._marcar()

        if marca_aceptada is not None:
            self._restaurar(marca_aceptada)

        return ultimo_aceptado

    # ------------------------------------------------------------------
    # Reconocedores por categoría
    # ------------------------------------------------------------------

    def _token_identificador(self, pos_i, linea_i, columna_i) -> Token:
        self._recorrer_afd(self._afd_id)
        lexema = self.strActual

        if self.tablaPalabrasReservadas.esPalabraReservada(lexema):
            tipo = self.tablaPalabrasReservadas.obtenerToken(lexema) or lexema
        else:
            tipo = "id"
            self._registrar_simbolo(lexema, linea_i)

        return Token(tipo, lexema, pos_i, linea_i, columna_i)

    def _token_numero(self, pos_i, linea_i, columna_i) -> Optional[Token]:
        estado = self._recorrer_afd(self._afd_num)

        if estado is None:
            # No debería ocurrir (entramos con dígito o ".dígito"),
            # pero se cubre por seguridad.
            if not self.strActual:
                self.sigCaracter()
            self._error("Literal numérico mal formado", self.strActual, linea_i, columna_i)
            return None

        # Un número no puede ir pegado a letras, dígitos o "_".
        # Cubre 123abc, 08, 09, 1_, 0x, 0b, 0xFG...
        if self.carSiguiente is not None and (
            self.carSiguiente.isalnum() or self.carSiguiente in "_$"
        ):
            while self.carSiguiente is not None and (
                self.carSiguiente.isalnum() or self.carSiguiente in "_$."
            ):
                self.sigCaracter()
            self._error("Literal numérico mal formado", self.strActual, linea_i, columna_i)
            return None

        tipo = self._afd_num.estados_aceptacion[estado]
        lexema = self.strActual

        # Aviso de rango: entero decimal sin sufijo fuera del rango de int
        if tipo == "nint" and self._fuera_de_rango_int(lexema):
            self._error("Literal entero fuera del rango de int (falta sufijo L)",
                        lexema, linea_i, columna_i)

        return Token(tipo, lexema, pos_i, linea_i, columna_i)

    def _token_operador(self, pos_i, linea_i, columna_i) -> Optional[Token]:
        estado = self._recorrer_afd(self._afd_op)

        if estado is None:
            c = self.carSiguiente
            self.sigCaracter()
            self._error("Carácter inválido", c, linea_i, columna_i)
            return None

        simbolo = self._afd_op.estados_aceptacion[estado]
        simbolo = {
            "|": "or_bit",
            "||": "or_log",
            "|=": "or_asig",
        }.get(simbolo, simbolo)
        return Token(simbolo, self.strActual, pos_i, linea_i, columna_i)

    def _token_cadena(self, pos_i, linea_i, columna_i) -> Optional[Token]:
        self.sigCaracter()  # comilla de apertura
        cerrada = False

        while self.carSiguiente is not None:
            c = self.carSiguiente
            if c == "\\":
                aviso = self._leer_escape()
                if aviso:
                    self._error(aviso, self.strActual, linea_i, columna_i)
                continue
            if c == '"':
                self.sigCaracter()
                cerrada = True
                break
            if c == "\n":
                break
            self.sigCaracter()

        if cerrada:
            return Token("cadena", self.strActual, pos_i, linea_i, columna_i)

        self._error("Cadena sin cerrar", self.strActual, linea_i, columna_i)
        return None

    def _token_caracter(self, pos_i, linea_i, columna_i) -> Optional[Token]:
        self.sigCaracter()  # comilla simple de apertura

        tiene_contenido = False
        escape_invalido = False
        if self.carSiguiente == "\\":
            tiene_contenido = True
            aviso = self._leer_escape()
            if aviso:
                escape_invalido = True
                self._error(aviso, self.strActual, linea_i, columna_i)
        elif self.carSiguiente is not None and self.carSiguiente not in "'\n":
            self.sigCaracter()
            tiene_contenido = True

        if self.carSiguiente == "'":
            self.sigCaracter()
            if tiene_contenido and not escape_invalido:
                return Token("caracter", self.strActual, pos_i, linea_i, columna_i)

        if self.carSiguiente is not None and self.carSiguiente not in "'\n":
            while self.carSiguiente is not None and self.carSiguiente not in "'\n":
                self.sigCaracter()
        if self.carSiguiente == "'":
            self.sigCaracter()

        self._error("Literal de carácter mal formado", self.strActual, linea_i, columna_i)
        return None

    # ------------------------------------------------------------------
    # Secuencias de escape
    # ------------------------------------------------------------------

    def _leer_escape(self) -> Optional[str]:
        """
        Consume una secuencia de escape completa.
        Devuelve None si es válida, o el mensaje de error si no lo es.
        """
        self.sigCaracter()  # la barra invertida
        c = self.carSiguiente

        if c is None:
            return "Secuencia de escape incompleta"

        if c == "u":
            while self.carSiguiente == "u":
                self.sigCaracter()
            digitos = 0
            while digitos < 4 and self.carSiguiente is not None and self.carSiguiente in self.HEX:
                self.sigCaracter()
                digitos += 1
            return None if digitos == 4 else "Secuencia Unicode mal formada"

        if c in self.ESCAPES_SIMPLES:
            self.sigCaracter()
            return None

        if c in "01234567":
            self.sigCaracter()
            consumidos = 1
            while consumidos < 3 and self.carSiguiente is not None and self.carSiguiente in "01234567":
                self.sigCaracter()
                consumidos += 1
            return None

        self.sigCaracter()
        return "Secuencia de escape inválida: \\" + c

    # ------------------------------------------------------------------
    # Tablas de apoyo
    # ------------------------------------------------------------------

    def _registrar_simbolo(self, nombre: str, linea: int):
        for s in self.tablaSimbolos:
            if s.nombre == nombre:
                s.contador += 1
                return
        self.tablaSimbolos.append(Simbolos(nombre, linea))

    def _error(self, mensaje: str, lexema: str, linea: int, columna: int):
        self.tablaErrores.append(ErrorLexico(mensaje, lexema, linea, columna))

    @staticmethod
    def _fuera_de_rango_int(lexema: str) -> bool:
        if lexema[-1] in "lLfFdD":
            return False
        limpio = lexema.replace("_", "")
        try:
            if limpio.lower().startswith("0x"):
                valor = int(limpio, 16)
            elif limpio.lower().startswith("0b"):
                valor = int(limpio, 2)
            elif len(limpio) > 1 and limpio.startswith("0"):
                valor = int(limpio, 8)
            else:
                valor = int(limpio, 10)
        except ValueError:
            return False
        return valor > 2147483648  # el literal 2147483648 solo es legal tras un "-"

    # ------------------------------------------------------------------
    # Reporte
    # ------------------------------------------------------------------

    def printReporte(self):
        print("--- TOKENS ---")
        for t in self.tablaTokens:
            print(t)

        print("\n--- SÍMBOLOS ---")
        for s in self.tablaSimbolos:
            print(s)

        print("\n--- ERRORES ---")
        if self.tablaErrores:
            for e in self.tablaErrores:
                print(e)
        else:
            print("Sin errores.")

    def reporte(self):
        return {
            "tokens": self.tablaTokens,
            "simbolos": self.tablaSimbolos,
            "errores": self.tablaErrores,
        }


if __name__ == "__main__":
    # Ojo: cadena RAW (r'''...''') para que Python NO traduzca \u0041
    # antes de que lo vea el lexer.
    codigo_fuente = r'''
public class Prueba {
    public static void main(String[] args) {
        byte a = 124;
        long d = 1262032L;
        float e = 3.12f;
        double f = .14e+12;
        int malo = 08;          // octal inválido
        int pegado = 123abc;    // número pegado a letras
        int enorme = 99999999999;
        char ok = '\u0041';
        char mal = '\q';
        String s = "hola\n";
        #
        num_final = (num >> 2) % 4 + (a * b);
        c += ++num;
    }
}
'''

    lexer = Lexer()
    lexer.lexerFuente(codigo_fuente)
    lexer.printReporte()
    print(lexer.tablaTokens)