from dominio.fase2_sintactico.coleccion_canonica.elemento import ElementoCanonica

class EstadoCanonica:
    def __init__(self, elementos, gramatica):
        self.elementos = list(dict.fromkeys(elementos))
        self.gramatica = gramatica

    def cerradura(self):
        presentes = set(self.elementos)
        cambio = True

        while cambio:
            cambio = False

            for elemento in list(self.elementos):
                simbolo = elemento.simbolo_siguiente()

                if simbolo in self.gramatica.no_terminales:
                    for produccion in self.gramatica.producciones_por_no_terminal.get(simbolo, []):
                        nuevo_elemento = ElementoCanonica(produccion)

                        if nuevo_elemento not in presentes:
                            presentes.add(nuevo_elemento)
                            self.elementos.append(nuevo_elemento)
                            cambio = True

        return self

    def simbolos_siguientes(self):
        simbolos = []

        for elemento in self.elementos:
            simbolo = elemento.simbolo_siguiente()

            if simbolo is not None and simbolo not in simbolos:
                simbolos.append(simbolo)

        return simbolos

    def ir_a(self, simbolo):
        nuevos_elementos = []

        for elemento in self.elementos:
            if elemento.simbolo_siguiente() == simbolo:
                nuevo_elemento = elemento.avanzar_punto()

                if nuevo_elemento is not None:
                    nuevos_elementos.append(nuevo_elemento)

        if not nuevos_elementos:
            return None

        nuevo_estado = EstadoCanonica(nuevos_elementos, self.gramatica)
        nuevo_estado.cerradura()

        return nuevo_estado

    def es_igual_a(self, otro_estado):
        return set(self.elementos) == set(otro_estado.elementos)

    def __eq__(self, otro):
        if not isinstance(otro, EstadoCanonica):
            return False
        return self.es_igual_a(otro)

    def __hash__(self):
        return hash(frozenset(self.elementos))

    def __str__(self):
        return "\n".join(str(elemento) for elemento in self.elementos)