class ErrorLexico:
    def __init__(self, mensaje: str, lexema: str, linea: int = 1, columna: int = 1):
        self.mensaje = mensaje      # "Carácter inválido", "Cadena sin cerrar", etc.
        self.lexema = lexema        # lo que se alcanzó a leer
        self.linea = linea
        self.columna = columna

    def __repr__(self):
        pass