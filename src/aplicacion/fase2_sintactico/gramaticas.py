"""Lectura de las gramáticas .txt que usan los algoritmos de la fase."""

import os
import tempfile

from aplicacion.errores import ErrorDeEntrada
from dominio.fase2_sintactico.gramatica.gramatica import Gramatica


def cargar(texto: str) -> Gramatica:
    """Gramatica solo sabe leer desde un archivo, así que se usa uno temporal."""
    with tempfile.TemporaryDirectory(prefix="pythonizer_") as carpeta:
        ruta = os.path.join(carpeta, "gramatica.txt")
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(texto)
        try:
            gramatica = Gramatica()
            gramatica.cargar_desde_txt(ruta)
        except (ValueError, OSError) as error:
            raise ErrorDeEntrada("Gramática inválida", str(error)) from error
    return gramatica


def cargar_aumentada(texto: str, quien: str) -> Gramatica:
    gramatica = cargar(texto)
    if not gramatica.es_aumentada():
        raise ErrorDeEntrada(
            "Gramática no aumentada",
            f"{quien} necesita una gramática aumentada: "
            "la primera producción debe ser de la forma S' → S $.")
    return gramatica
