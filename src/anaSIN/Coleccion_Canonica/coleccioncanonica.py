from anaSIN.Coleccion_Canonica.elementocanonica import ElementoCanonica
from anaSIN.Coleccion_Canonica.estadocanonica import EstadoCanonica


class ColeccionCanonica:
    def __init__(self, gramatica):
        self.gramatica = gramatica
        self.estados = []
        self.transiciones = {}
        self.estados_aceptacion = []
        self._indices = {}

    def _agregar_estado(self, estado):
        self._indices[estado] = len(self.estados)
        self.estados.append(estado)

    def construir(self):
        self.estados = []
        self.transiciones = {}
        self.estados_aceptacion = []
        self._indices = {}

        produccion_inicial = self.gramatica.producciones[0]
        estado_inicial = EstadoCanonica(
            [ElementoCanonica(produccion_inicial)],
            self.gramatica,
        ).cerradura()

        self._agregar_estado(estado_inicial)

        hay_cambios = True

        while hay_cambios:
            hay_cambios = False
            indice = 0

            while indice < len(self.estados):
                estado = self.estados[indice]

                if any(
                    elemento.esta_punto_final()
                    and elemento.produccion.izquierda
                    == self.gramatica.simbolo_inicial
                    for elemento in estado.elementos
                ) and indice not in self.estados_aceptacion:
                    self.estados_aceptacion.append(indice)

                for simbolo in estado.simbolos_siguientes():
                    if simbolo == '$':
                        if indice not in self.estados_aceptacion:
                            self.estados_aceptacion.append(indice)
                        continue

                    nuevo_estado = estado.ir_a(simbolo)

                    if nuevo_estado is None:
                        continue

                    if nuevo_estado not in self._indices:
                        self._agregar_estado(nuevo_estado)
                        hay_cambios = True

                    self.transiciones[(indice, simbolo)] = self._indices[nuevo_estado]

                indice += 1

        return self

    def mostrar(self):
        for indice, estado in enumerate(self.estados):
            print(f"I{indice}:")
            for elemento in estado.elementos:
                print(f"  {elemento}")
            print()

        for (origen, simbolo), destino in self.transiciones.items():
            print(f"ir_a(I{origen}, {simbolo}) = I{destino}")

        for indice in self.estados_aceptacion:
            print(f"ir_a(I{indice}, $) = aceptación")