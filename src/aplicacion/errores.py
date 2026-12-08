class ErrorDeEntrada(Exception):
    """Una entrada elegida por el usuario no sirve para el algoritmo (no es un
    fallo del programa). ``titulo`` encabeza el aviso."""

    def __init__(self, titulo: str, mensaje: str):
        super().__init__(mensaje)
        self.titulo = titulo
