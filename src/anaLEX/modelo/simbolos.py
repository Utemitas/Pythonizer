from typing import Optional

class Simbolos:
    def __init__(self, nombre: str, primera_linea: int):
        self.nombre = nombre
        self.primera_linea = primera_linea
        self.contador = 1

    def __repr__(self):
        return f"Simbolo(nombre={self.nombre!r}, primera_linea={self.primera_linea}, contador={self.contador})"