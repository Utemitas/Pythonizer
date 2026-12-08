from dominio.fase2_sintactico.coleccion_canonica.elemento import ElementoCanonica
from dominio.fase2_sintactico.coleccion_canonica.estado import EstadoCanonica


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

        indice = 0
        while indice < len(self.estados):
            estado = self.estados[indice]

            for simbolo in estado.simbolos_siguientes():
                # Aceptación: [S' -> S • $]  (gramática con $ en la producción)
                # Con $ no se genera un estado nuevo, solo se marca aceptación.
                if simbolo == '$':
                    if indice not in self.estados_aceptacion:
                        self.estados_aceptacion.append(indice)
                    continue

                nuevo_estado = estado.ir_a(simbolo)

                if nuevo_estado is None:
                    continue

                if nuevo_estado not in self._indices:
                    self._agregar_estado(nuevo_estado)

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