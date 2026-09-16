from typing import Optional

if __package__:
    from ..modelo.error_lexico import ErrorLexico
    from ..modelo.simbolos import Simbolos
    from ..modelo.token import Token
    from ..tablas.tabla_palabras_reservadas import TablaPalabrasReservadas
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from anaLEX.modelo.error_lexico import ErrorLexico
    from anaLEX.modelo.simbolos import Simbolos
    from anaLEX.modelo.token import Token
    from anaLEX.tablas.tabla_palabras_reservadas import TablaPalabrasReservadas

class EspecificacionAFD:
    LETRAS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_$"
    DIGITOS = "0123456789"

    def __init__(self):
        self.estados_aceptacion = {
            1: "IDENTIFICADOR",
        }
        self.transiciones = {
            0: {"letra": 1},
            1: {"letra": 1, "digito": 1},
        }

    def obtener_tipo_caracter(self, c: str) -> str:
        if c in self.LETRAS:  return "letra"
        if c in self.DIGITOS: return "digito"
        return "desconocido"

    def categoria_valida(self, estado: int, c: str) -> Optional[str]:
        posibles = self.transiciones.get(estado, {})
        tipo_c = self.obtener_tipo_caracter(c)
        return tipo_c if tipo_c in posibles else None


class AFDNumeros:
    HEXDIGITOS = "0123456789abcdefABCDEF"
    DIGITOS    = "0123456789"
    OCTALES    = "01234567"
    BINARIOS   = "01"

    # "cero" antes que "digito" para que "0" no se confunda con dígito genérico
    PRIORIDAD = ["cero", "hexdigito", "octal", "bin", "digito",
                 "x", "b", ".", "e", "p", "signo", "l", "f", "d", "_"]

    def __init__(self):
        self.estados_aceptacion = {
            1:  "nint",     # "0"
            2:  "nint",     # 123, 1_000
            5:  "nint",     # 0x1F
            8:  "nint",     # 0b101
            10: "nint",     # 017
            12: "ndouble",  # "5."
            13: "ndouble",  # "5.3"
            17: "ndouble",  # "5e10"
            24: "ndouble",  # "0x1.8p3"
            27: "ndouble",  # ".5"
            29: "nlong",    # sufijo L
            30: "nfloat",   # sufijo F
            31: "ndouble",  # sufijo D
        }

        self.transiciones = {
            0:  {"cero": 1, "digito": 2, ".": 26},

            # "0" y sus ramas (hex/bin/octal/decimal)
              1:  {"x": 4, "b": 7, "octal": 10, "_": 11,
                  ".": 12, "e": 15, "l": 29, "f": 30, "d": 31},

            # Decimal (empieza con 1-9)
              2:  {"digito": 2, "_": 3,
                  ".": 12, "e": 15, "l": 29, "f": 30, "d": 31},
            3: {"digito": 2},

            # Hexadecimal: 0x...
            4:  {"hexdigito": 5},
            5:  {"hexdigito": 5, "_": 6, ".": 19, "p": 22, "l": 29},
            6: {"hexdigito": 5},

            # Binario: 0b...
            7:  {"bin": 8},
            8:  {"bin": 8, "_": 9, "l": 29},
            9: {"bin": 8},

            # Octal: 0 seguido de 0-7
            10: {"octal": 10, "_": 11, "l": 29},
            11: {"octal": 10},

            # Punto decimal: "digitos." / "digitos.digitos"
            12: {"digito": 13, "e": 15, "f": 30, "d": 31},
            13: {"digito": 13, "_": 14, "e": 15, "f": 30, "d": 31},
            14: {"digito": 13},

            # Exponente decimal: (e|E)(+|-)?digitos
            15: {"signo": 16, "digito": 17},
            16: {"digito": 17},
            17: {"digito": 17, "_": 18, "f": 30, "d": 31},
            18: {"digito": 17},

            # Hexfloat: 0x hexdigitos ('.' hexdigitos?)? (p|P) exponente
            19: {"hexdigito": 20, "p": 22},
            20: {"hexdigito": 20, "_": 21, "p": 22},
            21: {"hexdigito": 20},
            22: {"signo": 23, "digito": 24},
            23: {"digito": 24},
            24: {"digito": 24, "_": 25, "f": 30, "d": 31},
            25: {"digito": 24},

            # Punto inicial: ".5"
            26: {"digito": 27},
            27: {"digito": 27, "_": 28, "e": 15, "f": 30, "d": 31},
            28: {"digito": 27},

            # Sufijos: estados terminales
            29: {}, 30: {}, 31: {},
        }

    def coincide(self, categoria: str, c: str) -> bool:
        if categoria == "cero":       return c == "0"
        if categoria == "digito":     return c in self.DIGITOS
        if categoria == "hexdigito":  return c in self.HEXDIGITOS
        if categoria == "octal":      return c in self.OCTALES
        if categoria == "bin":        return c in self.BINARIOS
        if categoria == "x":          return c in "xX"
        if categoria == "b":          return c in "bB"
        if categoria == ".":          return c == "."
        if categoria == "e":          return c in "eE"
        if categoria == "p":          return c in "pP"
        if categoria == "signo":      return c in "+-"
        if categoria == "l":          return c in "lL"
        if categoria == "f":          return c in "fF"
        if categoria == "d":          return c in "dD"
        if categoria == "_":          return c == "_"
        return False

    def categoria_valida(self, estado: int, c: str) -> Optional[str]:
        posibles = self.transiciones.get(estado, {})
        for categoria in self.PRIORIDAD:
            if categoria in posibles and self.coincide(categoria, c):
                return categoria
        return None

class AFDOperadores:
    def __init__(self):

        self.estados_aceptacion = {
            # Aritméticos
            1: "+",   2: "++",  3: "+=",
            4: "-",   5: "--",  6: "-=",  7: "->",
            8: "*",   9: "*=",
            10: "/",  11: "/=",
            12: "%",  13: "%=",

            # Asignación / relacional "="
            14: "=",   15: "==",

            # Relacionales y bits "<" ">"
            16: "<",   17: "<=",  18: "<<",  19: "<<=",
            20: ">",   21: ">=",  22: ">>",  23: ">>=",  24: ">>>", 25: ">>>=",

            # Lógico / relacional "!"
            26: "!",   27: "!=",

            # Lógico / bits "&"
            28: "&",   29: "&&",  30: "&=",

            # Lógico / bits "|"
            31: "|",   32: "||",  33: "|=",

            # Bits "^"
            34: "^",   35: "^=",

            # Bits "~"
            36: "~",

            # Otros: ":" "::"
            37: ":",   38: "::",

            # Otros: "?"
            39: "?",

            # Otros: "." "..."
            40: ".",   42: "...",

            # Delimitadores
            43: "(", 44: ")", 45: "{", 46: "}",
            47: "[", 48: "]", 49: ";", 50: ",", 51: "@",
        }

        self.transiciones = {
            0: {
                "+": 1, "-": 4, "*": 8, "/": 10, "%": 12,
                "=": 14, "<": 16, ">": 20, "!": 26,
                "&": 28, "|": 31, "^": 34, "~": 36,
                ":": 37, "?": 39, ".": 40,
                "(": 43, ")": 44, "{": 45, "}": 46,
                "[": 47, "]": 48, ";": 49, ",": 50, "@": 51,
            },

            # "+"
            1: {"+": 2, "=": 3}, 2: {}, 3: {},

            # "-"
            4: {"-": 5, "=": 6, ">": 7}, 5: {}, 6: {}, 7: {},

            # "*"
            8: {"=": 9}, 9: {},

            # "/"
            10: {"=": 11}, 11: {},

            # "%"
            12: {"=": 13}, 13: {},

            # "="
            14: {"=": 15}, 15: {},

            # "<"
            16: {"=": 17, "<": 18}, 17: {},
            18: {"=": 19}, 19: {},

            # ">"
            20: {"=": 21, ">": 22}, 21: {},
            22: {"=": 23, ">": 24}, 23: {},
            24: {"=": 25}, 25: {},

            # "!"
            26: {"=": 27}, 27: {},

            # "&"
            28: {"&": 29, "=": 30}, 29: {}, 30: {},

            # "|"
            31: {"|": 32, "=": 33}, 32: {}, 33: {},

            # "^"
            34: {"=": 35}, 35: {},

            # "~"
            36: {},

            # ":"
            37: {":": 38}, 38: {},

            # "?"
            39: {},

            # "." / "..."
            40: {".": 41},
            41: {".": 42},
            42: {},

            # Delimitadores
            43: {}, 44: {}, 45: {}, 46: {},
            47: {}, 48: {}, 49: {}, 50: {}, 51: {},
        }

    def categoria_valida(self, estado: int, c: str) -> Optional[str]:
        posibles = self.transiciones.get(estado, {})
        return c if c in posibles else None




#Clase ANALEX, poner en el archivo correspondiente
class AnaLex:
    OPERADORES_INICIALES = set("+-*/%=<>!&|^~:?.(){}[];,@")

    def __init__(self):
        self.afd_identificadores = EspecificacionAFD()
        self.afd_numeros = AFDNumeros()
        self.afd_operadores = AFDOperadores()
        self.tabla_palabras_reservadas = TablaPalabrasReservadas()

        # Las tres listas solicitadas
        self.lista_tokens: list[Token] = []
        self.lista_simbolos: list[Simbolos] = []
        self.lista_errores: list[ErrorLexico] = []

        # Estado del cursor sobre el código fuente
        self.codigo = ""
        self.i = 0
        self.n = 0
        self.linea = 1
        self.columna = 1

    # Punto de entrada
    def analizar(self, codigo: str):
        self.codigo = codigo
        self.i = 0
        self.n = len(codigo)
        self.linea = 1
        self.columna = 1
        self.lista_tokens = []
        self.lista_simbolos = []
        self.lista_errores = []

        while self.i < self.n:
            c = self._actual()
            if c is None:
                break

            # 1. Espacios en blanco (incluye saltos de línea)
            if c.isspace():
                self._avanzar()
                continue

            # 2. Comentarios
            if c == "/" and self._siguiente() == "/":
                self._consumir_comentario_linea()
                continue
            if c == "/" and self._siguiente() == "*":
                self._consumir_comentario_bloque()
                continue

            # 3. Cadenas y caracteres literales
            if c == '"':
                self._consumir_cadena()
                continue
            if c == "'":
                self._consumir_caracter_literal()
                continue

            # 4. Números: dígito, o punto seguido de dígito (".5")
            sig = self._siguiente()
            if c.isdigit() or (c == "." and sig is not None and sig.isdigit()):
                self._escanear_numero()
                continue

            # 5. Identificadores / palabras reservadas
            if c in self.afd_identificadores.LETRAS:
                self._escanear_identificador()
                continue

            # 6. Operadores y delimitadores
            if c in self.OPERADORES_INICIALES:
                self._escanear_operador()
                continue

            # 7. Carácter no reconocido por ninguna regla -> error léxico
            self.lista_errores.append(
                ErrorLexico("Carácter inválido", c, self.linea, self.columna)
            )
            self._avanzar()

    # Utilidades de cursor
    def _avanzar(self) -> str:
        c = self.codigo[self.i]
        self.i += 1
        if c == "\n":
            self.linea += 1
            self.columna = 1
        else:
            self.columna += 1
        return c

    def _actual(self) -> Optional[str]:
        return self.codigo[self.i] if self.i < self.n else None

    def _siguiente(self) -> Optional[str]:
        return self.codigo[self.i + 1] if self.i + 1 < self.n else None

    def _reposicionar(self, desde: int, hasta: int, linea_inicio: int, columna_inicio: int):
        """Recoloca linea/columna tras aceptar un lexema (por si el AFD leyó de más)."""
        self.i = hasta
        fragmento = self.codigo[desde:hasta]
        saltos = fragmento.count("\n")
        if saltos > 0:
            self.linea = linea_inicio + saltos
            self.columna = len(fragmento) - fragmento.rfind("\n")
        else:
            self.linea = linea_inicio
            self.columna = columna_inicio + len(fragmento)

    # Tabla de símbolos
    def _buscar_simbolo(self, nombre: str) -> Optional[Simbolos]:
        for s in self.lista_simbolos:
            if s.nombre == nombre:
                return s
        return None

    def _registrar_identificador(self, lexema: str, linea: int):
        existente = self._buscar_simbolo(lexema)
        if existente is None:
            self.lista_simbolos.append(Simbolos(lexema, linea))
        else:
            existente.contador += 1

    # Escaneo con AFD: identificadores y palabras reservadas
    def _escanear_identificador(self):
        estado = 0
        inicio, linea_i, columna_i = self.i, self.linea, self.columna
        ultimo_aceptado, pos_aceptada = None, self.i

        while self.i < self.n:
            c = self.codigo[self.i]
            categoria = self.afd_identificadores.categoria_valida(estado, c)
            if categoria is None:
                break
            estado = self.afd_identificadores.transiciones[estado][categoria]
            self._avanzar()
            if estado in self.afd_identificadores.estados_aceptacion:
                ultimo_aceptado, pos_aceptada = estado, self.i

        # Un identificador siempre se acepta si empezó con letra válida
        lexema = self.codigo[inicio:pos_aceptada]
        self._reposicionar(inicio, pos_aceptada, linea_i, columna_i)

        if self.tabla_palabras_reservadas.esPalabraReservada(lexema):
            tipo = self.tabla_palabras_reservadas.obtenerToken(lexema) or lexema
        else:
            tipo = 'id."' + lexema + '"'
            self._registrar_identificador(lexema, linea_i)

        self.lista_tokens.append(Token(tipo , lexema, inicio, linea_i, columna_i))

    # Escaneo con AFD: números
    def _escanear_numero(self):
        estado = 0
        inicio, linea_i, columna_i = self.i, self.linea, self.columna
        ultimo_aceptado, pos_aceptada = None, self.i

        while self.i < self.n:
            c = self.codigo[self.i]
            categoria = self.afd_numeros.categoria_valida(estado, c)
            if categoria is None:
                break
            estado = self.afd_numeros.transiciones[estado][categoria]
            self._avanzar()
            if estado in self.afd_numeros.estados_aceptacion:
                ultimo_aceptado, pos_aceptada = estado, self.i

        if ultimo_aceptado is not None:
            tipo = self.afd_numeros.estados_aceptacion[ultimo_aceptado]
            lexema = self.codigo[inicio:pos_aceptada]

            if tipo in ("nfloat", "ndouble", "nlong", "nint"):
                tipo = tipo + "." + lexema

            self._reposicionar(inicio, pos_aceptada, linea_i, columna_i)
            self.lista_tokens.append(Token(tipo, lexema, inicio, linea_i, columna_i))
        else:
            lexema_err = self.codigo[inicio:self.i] or self.codigo[inicio]
            self.lista_errores.append(
                ErrorLexico("Literal numérico mal formado", lexema_err, linea_i, columna_i)
            )
            self._reposicionar(inicio, max(self.i, inicio + 1), linea_i, columna_i)

    # Escaneo con AFD: operadores y delimitadores
    def _escanear_operador(self):
        estado = 0
        inicio, linea_i, columna_i = self.i, self.linea, self.columna
        ultimo_aceptado, pos_aceptada = None, self.i

        while self.i < self.n:
            c = self.codigo[self.i]
            categoria = self.afd_operadores.categoria_valida(estado, c)
            if categoria is None:
                break
            estado = self.afd_operadores.transiciones[estado][categoria]
            self._avanzar()
            if estado in self.afd_operadores.estados_aceptacion:
                ultimo_aceptado, pos_aceptada = estado, self.i

        if ultimo_aceptado is not None:
            simbolo = self.afd_operadores.estados_aceptacion[ultimo_aceptado]
            lexema = self.codigo[inicio:pos_aceptada]
            self._reposicionar(inicio, pos_aceptada, linea_i, columna_i)
            self.lista_tokens.append(Token(simbolo, lexema, inicio, linea_i, columna_i))
        else:
            c_err = self.codigo[inicio]
            self.lista_errores.append(
                ErrorLexico("Carácter inválido", c_err, linea_i, columna_i)
            )
            self._reposicionar(inicio, inicio + 1, linea_i, columna_i)

    # Rutinas auxiliares fuera de los AFD por transición de categoría
    def _consumir_comentario_linea(self):
        while self.i < self.n and self._actual() != "\n":
            self._avanzar()

    def _consumir_comentario_bloque(self):
        linea_inicio, columna_inicio = self.linea, self.columna
        self._avanzar()  # "/"
        self._avanzar()  # "*"
        cerrado = False
        while self.i < self.n:
            if self._actual() == "*" and self._siguiente() == "/":
                self._avanzar()
                self._avanzar()
                cerrado = True
                break
            self._avanzar()
        if not cerrado:
            self.lista_errores.append(
                ErrorLexico("Comentario de bloque sin cerrar", "/*", linea_inicio, columna_inicio)
            )

    def _consumir_cadena(self):
        linea_inicio, columna_inicio = self.linea, self.columna
        inicio = self.i
        self._avanzar()  # comilla de apertura
        cerrada = False
        while self.i < self.n:
            c = self._actual()
            if c == "\\":
                self._avanzar()
                if self.i < self.n:
                    self._avanzar()
                continue
            if c == '"':
                self._avanzar()
                cerrada = True
                break
            if c == "\n":
                break
            self._avanzar()

        lexema = self.codigo[inicio:self.i]
        if cerrada:
            self.lista_tokens.append(Token("cadena", lexema, inicio, linea_inicio, columna_inicio))
        else:
            self.lista_errores.append(
                ErrorLexico("Cadena sin cerrar", lexema, linea_inicio, columna_inicio)
            )

    def _consumir_caracter_literal(self):
        linea_inicio, columna_inicio = self.linea, self.columna
        inicio = self.i
        self._avanzar()  # comilla simple de apertura
        if self._actual() == "\\":
            self._avanzar()
            if self.i < self.n:
                self._avanzar()
        elif self._actual() is not None:
            self._avanzar()

        cerrado = self._actual() == "'"
        if cerrado:
            self._avanzar()

        lexema = self.codigo[inicio:self.i]
        if cerrado:
            self.lista_tokens.append(Token("caracter", lexema, inicio, linea_inicio, columna_inicio))
        else:
            self.lista_errores.append(
                ErrorLexico("Literal de carácter mal formado", lexema, linea_inicio, columna_inicio)
            )

if __name__ == "__main__":
    codigo_fuente = '''
import java.util.Scanner;

public class test3{
    public static void main(String[] args) {
        //Enteros
        byte a = 124;
        short b = 666;
        int c = 1224;
        long d = 1262032L;
        /*
        Coma
        Flotante
         */

        float e = 3.12f;
        double f = .14e+12;
        #

        Scanner input = new Scanner(System.in);
        int num = 0;
        float num_final;  
        boolean entradaValida = false;
        while(!entradaValida){
            try {
                System.out.println("Ingresa un numero entre 1 y 5:");
                num = input.nextInt();
                if (num >=1 && num <=5){
                    entradaValida = true;


                } else{
                    System.out.println("Error: El numero debe estar entre 1 y 5.");

                }
            } catch (Exception E) {
                // TODO: handle exception
                System.err.println("Ingresa una entrada valida");

            }
        }
        switch (num) {
            case 1:
                
                num_final = (num >> 2) % 4 + (a * b);
                c += ++num; 
                entradaValida = (c > b) && (a != 100);
                break;
                ¿¿ 


            case 2:
                
                int mascara = 0b1010;
                num_final = (float) ((c & mascara) | (b ^ a) << 1);
                break;

            case 3:
                `
                num_final = (e <= f) ? (float)(f / e) : (float)(f - e);
                num--;
                break;

            case 4:
                boolean condicion = !(num == 4);
                num_final = (!condicion) ? (b % c) * e : 0.0f;
                break;

            case 5:
                num_final = (float) (d +  ~c);
                c *= num--;
                break;
        
            default:
                num_final = 0.0f;
                break;
        }

        
        System.out.println("El resultado es: " + num_final);
        input.close();

        // Comentario al azar
        char $c = 'A';
        char _Unicode$ = '\u0041';


    }
}
    '''

    lexer = AnaLex()
    lexer.analizar(codigo_fuente)

    print("--- TOKENS ---")
    for t in lexer.lista_tokens:
        print(t)

    print("\n--- SÍMBOLOS ---")
    for s in lexer.lista_simbolos:
        print(s)

    print("\n--- ERRORES ---")
    if lexer.lista_errores:
        for e in lexer.lista_errores:
            print(e)
    else:
        print("Sin errores.")