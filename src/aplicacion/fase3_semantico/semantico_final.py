"""Analizador semántico LR con la gramática y las acciones de Java del proyecto."""

from typing import Dict

from aplicacion.fase2_sintactico.sintactico_lr import ResultadoLR
from aplicacion.fase3_semantico import semantico
from dominio.fase3_semantico.java_python import traduccion_java  # noqa: F401 (registra las funciones)
from rutas import ACCIONES_JAVA, GRAMATICA_JAVA

ARCHIVOS = {"gramatica": GRAMATICA_JAVA, "acciones": ACCIONES_JAVA}


def ejecutar(textos: Dict[str, str], codigo: str) -> ResultadoLR:
    """``textos``: el contenido de cada uno de ``ARCHIVOS``."""
    return semantico.ejecutar(textos["gramatica"], textos["acciones"], codigo)
