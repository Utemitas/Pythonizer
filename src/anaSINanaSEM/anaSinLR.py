from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from anaSINanaSEM.Tabla_Analisis.tabla_analisis import TablaAnalisis
from anaSINanaSEM.Coleccion_Canonica.coleccioncanonica import ColeccionCanonica
from anaSINanaSEM.primeros_siguientes.siguientes import Siguientes
from anaSINanaSEM.primeros_siguientes.primeros import Primeros


class AnaSinLR:
    def __init__(self, tiraTokens, gramatica):
        if not gramatica.es_aumentada():
            raise ValueError(
                "La gramática no está aumentada: el análisis LR requiere "
                "una producción inicial de la forma S' -> S $."
            )
        self.gramatica = gramatica

        self.tiraTokens = [
            "$" if getattr(token, "tipo", token) == "EOF" else token
            for token in tiraTokens
        ]

        self.primeros = Primeros(self.gramatica)
        self.primeros.calcular()
        self.siguientes = Siguientes(self.gramatica, self.primeros)
        self.siguientes.calcular()
        self.coleccion = ColeccionCanonica(self.gramatica)
        self.coleccion.construir()

        self.tablaAS = TablaAnalisis(self.gramatica, self.coleccion, self.siguientes).construir()

        # Pila de valores, paralela a los símbolos de self.pila: al desplazar
        # guarda el Token (con su lexema); al reducir, None por el no terminal.
        self.pila_valores = []

        # Datos de como el ANALSIN se va trabajando
        self.hist_pila = []
        self.hist_entrada = []
        self.hist_salida = []

    def analizar(self, mostrar=True):
        entrada = list(self.tiraTokens)
        if not entrada or self._simbolo_token(entrada[-1]) != "$":
            entrada.append("$")

        puntero = 0
        self.pila = [0]
        self.pila_valores = []

        # Valores vacios
        self.hist_pila = []
        self.hist_entrada = []
        self.hist_salida = []

        while True:
            estado = self.pila[-1]
            simbolo = self._simbolo_token(entrada[puntero])
            accion = self.tablaAS.obtener_accion(estado, simbolo)

            if accion.startswith("d"):
                destino = self._numero_accion(accion, "desplazamiento")
                self._registrar(entrada, puntero, accion)

                self.pila.extend((simbolo, destino))
                self.pila_valores.append(self._valor_desplazado(entrada[puntero]))
                puntero += 1
                continue

            if accion.startswith("r"):
                numero = self._numero_accion(accion, "reducción")
                produccion = self.gramatica.producciones[numero]
                simbolos = [
                    simbolo
                    for simbolo in produccion.derecha
                    if simbolo != "ε"
                ]

                self._registrar(entrada, puntero, f"{accion}: {produccion}")

                elementos_a_sacar = 2 * len(simbolos)
                valores = []
                if elementos_a_sacar:
                    del self.pila[-elementos_a_sacar:]
                    valores = self.pila_valores[-len(simbolos):]
                    del self.pila_valores[-len(simbolos):]

                estado_anterior = self.pila[-1]
                destino = self.tablaAS.obtener_ir_a(
                    estado_anterior,
                    produccion.izquierda,
                )
                if destino == "error":
                    self._registrar(
                        entrada,
                        puntero,
                        f"error: Ir_a({estado_anterior}, {produccion.izquierda})",
                    )
                    if mostrar:
                        self.mostrar_traza()
                    raise SyntaxError(
                        "No existe transición Ir_a("
                        f"{estado_anterior}, {produccion.izquierda}) "
                            f"al reducir {produccion}. "
                            f"{self._mensaje_simbolos_esperados(estado_anterior)}"
                    )

                self.pila.extend((produccion.izquierda, destino))
                self.pila_valores.append(
                    self._valor_reducido(numero, produccion, valores)
                )
                continue

            if accion == "aceptar":
                self._registrar(entrada, puntero, "aceptar")
                if mostrar:
                    self.mostrar_traza()
                return True

            self._registrar(entrada, puntero, f"error: {accion}")
            if mostrar:
                self.mostrar_traza()
            raise SyntaxError(
                f"Error sintáctico en el token {simbolo!r}, "
                f"estado {estado}; acción: {accion!r}. "
                f"{self._mensaje_simbolos_esperados(estado)}"
            )


    # ------------------------------------------------------------------
    # Ganchos de la pila de valores (los redefine el analizador semántico)
    # ------------------------------------------------------------------
    def _valor_desplazado(self, token):
        """Valor que se apila al desplazar `token`."""
        return token

    def _valor_reducido(self, numero, produccion, valores):
        """Valor que se apila por el no terminal al reducir con la regla
        `numero`; `valores` son los que se sacaron, en orden izquierda-derecha."""
        return None

    def _mensaje_simbolos_esperados(self, estado):
        esperados = [
            terminal
            for terminal in self.tablaAS.columnas_terminales
            if self.tablaAS.obtener_accion(estado, terminal) != "error"
        ]
        if "$" in esperados:
            esperados.remove("$")
        if not esperados:
            return "No se esperaba ningún símbolo en este estado."
        if len(esperados) == 1:
            return f"Se esperaba el símbolo: {esperados[0]}."
        return "Se esperaban los símbolos: " + ", ".join(esperados) + "."

    def _registrar(self, entrada, puntero, accion):
        self.hist_pila.append(list(self.pila))
        self.hist_entrada.append(
            [self._simbolo_token(token) for token in entrada[puntero:]]
        )
        self.hist_salida.append(accion)

    def mostrar_traza(self):
        print(f"{'PILA':<40}{'ENTRADA':<35}SALIDA")
        print("-" * 100)
        for pila, entrada, salida in zip(
            self.hist_pila, self.hist_entrada, self.hist_salida
        ):
            print(f"{str(pila):<40}{str(entrada):<35}{salida}")

    @staticmethod
    def _simbolo_token(token):
        simbolo = getattr(token, "tipo", token)
        return "$" if simbolo == "EOF" else simbolo

    @staticmethod
    def _numero_accion(accion, nombre):
        try:
            return int(accion[1:])
        except (TypeError, ValueError) as error:
            raise ValueError(f"Acción de {nombre} inválida: {accion!r}.") from error


if __name__ == "__main__":
    from anaLEX.motor.lexer import Lexer
    from anaSINanaSEM.gramatica import Gramatica

    fuente = "push(0)"
    lexer = Lexer()
    tira_tokens = lexer.lexerFuente(fuente)

    print("Tokens generados por el análisis léxico:")
    for token in tira_tokens:
        print(token)

    gramatica = Gramatica()
    gramatica.no_terminales = {"S'", "S"}
    gramatica.terminales = {"id", "(", "nint", ")", "$"}
    gramatica.simbolo_inicial = "S'"
    gramatica.agregar_produccion("S' -> S $", 1)
    gramatica.agregar_produccion("S -> id ( nint )", 2)

    print(f"\nAnálisis sintáctico de: {fuente}")
    analizador = AnaSinLR(tira_tokens, gramatica)
    analizador.analizar()