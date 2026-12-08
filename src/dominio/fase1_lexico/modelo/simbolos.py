from typing import Optional

class Simbolos:
    def __init__(
        self,
        nombre: str,
        primera_linea: int,
        tipo_dato: str = "",
        valor=None,
        metodo_funcion: str = "",
        categoria: str = "",
    ):
        self.nombre = nombre
        self.primera_linea = primera_linea
        self.contador = 1
        self.tipo_dato = tipo_dato
        self.valor = valor
        self.metodo_funcion = metodo_funcion
        self.categoria = categoria

    def __repr__(self):
        return (
            f"Simbolo(nombre={self.nombre!r}, primera_linea={self.primera_linea}, "
            f"contador={self.contador}, tipo_dato={self.tipo_dato!r}, "
            f"valor={self.valor!r}, metodo_funcion={self.metodo_funcion!r}, "
            f"categoria={self.categoria!r})"
        )