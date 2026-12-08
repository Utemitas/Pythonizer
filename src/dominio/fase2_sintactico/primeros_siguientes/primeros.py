
from dominio.fase2_sintactico.gramatica.gramatica import Gramatica


class Primeros:
    def __init__(self, gramatica):
        self.gramatica = gramatica
        self.primeros = {}

    def calcular(self):
        self.primeros = {
            no_terminal: set()
            for no_terminal in self.gramatica.no_terminales
        }

        cambio = True

        while cambio:
            cambio = False

            for produccion in self.gramatica.producciones:
                izquierda = produccion.izquierda
                derecha = produccion.derecha

                cantidad_antes = len(self.primeros[izquierda])

                for simbolo in derecha:
                    if simbolo == 'ε':
                        self.primeros[izquierda].add('ε')
                        break

                    if simbolo in self.gramatica.no_terminales:
                        self.primeros[izquierda].update(
                            self.primeros[simbolo] - {'ε'}
                        )

                        if 'ε' not in self.primeros[simbolo]:
                            break
                    else:
                        self.primeros[izquierda].add(simbolo)
                        break

                if len(self.primeros[izquierda]) > cantidad_antes:
                    cambio = True

        return self.primeros

    def obtener(self, simbolo):
        if simbolo in self.primeros:
            return self.primeros[simbolo]

        if (
            simbolo in self.gramatica.terminales
            or simbolo == 'ε'
        ):
            return {simbolo}

        raise ValueError(
            f"El simbolo '{simbolo}' no existe en la gramatica."
        )

    def primeros_de_secuencia(self, secuencia):
        resultado = set()

        if not secuencia:
            resultado.add('ε')
            return resultado

        todos_anulables = True

        for simbolo in secuencia:
            primeros_simbolo = self.obtener(simbolo)

            resultado.update(
                primeros_simbolo - {'ε'}
            )

            if 'ε' not in primeros_simbolo:
                todos_anulables = False
                break

        if todos_anulables:
            resultado.add('ε')

        return resultado
