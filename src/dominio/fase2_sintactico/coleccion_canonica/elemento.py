from dominio.fase2_sintactico.gramatica.produccion import Produccion

class ElementoCanonica:
    def __init__(self, produccion, posicion_punto=0):
        self.produccion = produccion
        self.posicion_punto = posicion_punto

    def _derecha(self):
        derecha = self.produccion.derecha
        if derecha == ['ε']:
            return []
        return derecha

    def simbolo_siguiente(self):
        derecha = self._derecha()
        if self.posicion_punto < len(derecha):
            return derecha[self.posicion_punto]
        return None

    def esta_punto_final(self):
        return self.posicion_punto >= len(self._derecha())

    def avanzar_punto(self):
        if self.esta_punto_final():
            return None
        return ElementoCanonica(self.produccion, self.posicion_punto + 1)

    def __eq__(self, otro):
        if not isinstance(otro, ElementoCanonica):
            return False
        return (
            self.produccion.izquierda == otro.produccion.izquierda
            and self.produccion.derecha == otro.produccion.derecha
            and self.posicion_punto == otro.posicion_punto
        )

    def __hash__(self):
        return hash((
            self.produccion.izquierda,
            tuple(self.produccion.derecha),
            self.posicion_punto,
        ))

    def __str__(self):
        derecha = list(self._derecha())
        derecha.insert(self.posicion_punto, '•')
        return f"[{self.produccion.izquierda} -> {' '.join(derecha)}]"