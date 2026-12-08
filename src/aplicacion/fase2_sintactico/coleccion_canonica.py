"""Colección canónica LR(0)."""

from aplicacion.fase2_sintactico import gramaticas
from dominio.fase2_sintactico.coleccion_canonica.coleccion import ColeccionCanonica


def ejecutar(texto_gramatica: str) -> ColeccionCanonica:
    gramatica = gramaticas.cargar_aumentada(texto_gramatica, "La colección canónica")
    return ColeccionCanonica(gramatica).construir()
