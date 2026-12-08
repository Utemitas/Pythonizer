from dominio.fase3_semantico.esquema_traduccion.expresion_semantica import ParserAccion


class AccionSemantica:
    """Una regla  destino.attr = expresión  asociada a una producción.

    - destino.posicion == 0  -> atributo sintetizado (del lado izquierdo).
    - destino.posicion  > 0  -> atributo heredado (de un símbolo del lado
      derecho); en LR se resuelve con evaluación diferida.
    """

    def __init__(self, texto, destino, expresion, linea=None):
        self.texto = texto
        self.destino = destino
        self.expresion = expresion
        self.linea = linea

    @classmethod
    def desde_texto(cls, texto, izquierda, derecha, linea=None):
        """Parsea `texto` (sin llaves) y resuelve sus referencias contra la
        producción `izquierda -> derecha` (lado derecho sin ε)."""
        destino, expresion = ParserAccion(texto, linea).parsear()
        for referencia in [destino] + expresion.referencias():
            referencia.resolver(izquierda, derecha, linea)
        return cls(texto.strip(), destino, expresion, linea)

    @property
    def es_heredada(self):
        return self.destino.posicion > 0

    @property
    def es_sintetizada(self):
        return self.destino.posicion == 0

    def dependencias(self):
        return self.expresion.referencias()

    def ejecutar(self, obtener):
        """Evalúa la expresión. `obtener(ref)` da el valor de cada referencia."""
        return self.expresion.evaluar(obtener)

    def __str__(self):
        return f"{{{self.destino} = {self.expresion}}}"

    def __repr__(self):
        tipo = "heredada" if self.es_heredada else "sintetizada"
        return f"AccionSemantica({self}, {tipo})"
