class Token:
    TIPOS_NUMERICOS = {"nint", "nlong", "nfloat", "ndouble"}

    def __init__(self, tipo: str, lexema: str, posicion: int, linea: int = 1, columna: int = 1):
        self.tipo = tipo
        self.lexema = lexema
        self.posicion = posicion
        self.linea = linea
        self.columna = columna

    @property
    def tipo_lexema(self) -> str:
        """Representación del token para reportes y tablas."""
        if self.tipo == "id":
            return f'{self.tipo}."{self.lexema}"'
        if self.tipo in self.TIPOS_NUMERICOS:
            return f"{self.tipo}.{self.lexema}"
        return self.tipo

    def __repr__(self):
        return f"Token({self.tipo_lexema}, L{self.linea}:C{self.columna})"
