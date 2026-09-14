class Token:
    def __init__(self, tipo: str, lexema: str, posicion: int, linea: int = 1, columna: int = 1):
        self.tipo = tipo
        self.lexema = lexema
        self.posicion = posicion
        self.linea = linea
        self.columna = columna
 
