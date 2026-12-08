class Token:
    # tokens cuyo lexema es un valor; en los demás el tipo ya lo dice todo
    TIPOS_CON_VALOR = {"nint", "nlong", "nfloat", "ndouble", "cadena", "caracter"}

    def __init__(self, tipo: str, lexema: str, posicion: int, linea: int = 1, columna: int = 1):
        self.tipo = tipo
        self.lexema = lexema
        self.posicion = posicion
        self.linea = linea
        self.columna = columna

    @property
    def tipo_lexema(self) -> str:
        """El token con su valor léxico: ``id."x"``, ``nint.5``, ``cadena."hola"``."""
        if self.tipo == "id":
            return f'{self.tipo}."{self.lexema}"'
        if self.tipo in self.TIPOS_CON_VALOR:
            return f"{self.tipo}.{self.lexema}"
        return self.tipo

    def __repr__(self):
        return f"Token({self.tipo_lexema}, L{self.linea}:C{self.columna})"
