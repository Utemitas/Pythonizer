from ..gramatica import Gramatica

class Siguientes:
    def __init__(self, gramatica, primeros):
        self.gramatica = gramatica
        self.primeros = primeros
        self.siguientes = {}

    def calcular(self):
        self.siguientes = {
            no_terminal: set()
            for no_terminal in self.gramatica.no_terminales
        }

        self.siguientes[self.gramatica.simbolo_inicial].add('$')

        cambio = True

        while cambio:
            cambio = False

            for produccion in self.gramatica.producciones:
                izquierda = produccion.izquierda
                derecha = produccion.derecha

                for i, simbolo in enumerate(derecha):
                    if simbolo not in self.gramatica.no_terminales:
                        continue

                    beta = derecha[i + 1:]

                    primeros_beta = self.primeros.primeros_de_secuencia(beta)

                    cantidad_antes = len(self.siguientes[simbolo])

                    self.siguientes[simbolo].update(primeros_beta - {'ε'})

                    if len(self.siguientes[simbolo]) > cantidad_antes:
                        cambio = True

                    if 'ε' in primeros_beta:
                        cantidad_antes = len(self.siguientes[simbolo])

                        self.siguientes[simbolo].update(self.siguientes[izquierda])

                        if len(self.siguientes[simbolo]) > cantidad_antes:
                            cambio = True

        return self.siguientes

    def obtener(self, no_terminal):
        if no_terminal in self.siguientes:
            return self.siguientes[no_terminal]

        raise ValueError(
            f"El simbolo '{no_terminal}' no es un ""no terminal"" en la gramatica"
        )
