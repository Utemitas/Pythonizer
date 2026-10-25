from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parents[1]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from anaSIN.Tabla_Analisis.tabla_analisis import TablaAnalisis
from anaSIN.Coleccion_Canonica.coleccioncanonica import ColeccionCanonica
from anaSIN.primeros_siguientes.siguientes import Siguientes
from anaSIN.primeros_siguientes.primeros import Primeros


class AnaSinLR:
    def __init__(self, tiraTokens, gramatica):
        self.tiraTokens = [
            "$" if getattr(token, "tipo", token) == "EOF" else token
            for token in tiraTokens
        ]
        self.gramatica = gramatica

        self.primeros = Primeros(self.gramatica)
        self.primeros.calcular()
        self.siguientes = Siguientes(self.gramatica, self.primeros)
        self.siguientes.calcular()
        self.coleccion = ColeccionCanonica(self.gramatica)
        self.coleccion.construir()

        self.tablaAS = TablaAnalisis(self.gramatica, self.coleccion, self.siguientes).construir()

    def analizar(self, mostrar=True):
        entrada = list(self.tiraTokens)
        if not entrada or self._simbolo_token(entrada[-1]) != "$":
            entrada.append("$")

        puntero = 0
        self.pila = [0]

        while True:
            estado = self.pila[-1]
            simbolo = self._simbolo_token(entrada[puntero])
            accion = self.tablaAS.obtener_accion(estado, simbolo)

            if accion.startswith("d"):
                destino = self._numero_accion(accion, "desplazamiento")
                if mostrar:
                    print(self.pila, end = "\t")
                    print(entrada[puntero:], end="\t\t\t\t\t")
                    print(accion)
                    
                self.pila.extend((simbolo, destino))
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

                if mostrar:
                    print(self.pila, end = "\t")
                    print(entrada[puntero:], end="\t\t\t\t\t")
                    print(f"{accion}: {produccion}")

                elementos_a_sacar = 2 * len(simbolos)
                if elementos_a_sacar:
                    del self.pila[-elementos_a_sacar:]

                estado_anterior = self.pila[-1]
                destino = self.tablaAS.obtener_ir_a(
                    estado_anterior,
                    produccion.izquierda,
                )
                if destino == "error":
                    raise SyntaxError(
                        "No existe transición Ir_a("
                        f"{estado_anterior}, {produccion.izquierda}) "
                        f"al reducir {produccion}."
                    )

                self.pila.extend((produccion.izquierda, destino))
                continue

            if accion == "aceptar":
                if mostrar:
                    print(self.pila, end = "\t")
                    print(entrada[puntero:], end="\t\t\t\t\t")
                    print("aceptar")
                return True

            raise SyntaxError(
                f"Error sintáctico en el token {simbolo!r}, "
                f"estado {estado}; acción: {accion!r}."
            )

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
    from anaSIN.gramatica import Gramatica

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
    AnaSinLR(tira_tokens, gramatica).analizar()