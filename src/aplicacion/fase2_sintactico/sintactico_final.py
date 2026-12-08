"""Analizador sintáctico LR con la gramática de Java del proyecto."""

from aplicacion.fase2_sintactico.sintactico_lr import ResultadoLR, correr
from dominio.fase2_sintactico.analizador_lr.ana_sin_lr import AnaSinLR
from dominio.fase2_sintactico.gramatica.gramatica import Gramatica
from rutas import GRAMATICA_JAVA


def ejecutar(codigo: str) -> ResultadoLR:
    gramatica = Gramatica()
    gramatica.cargar_desde_txt(GRAMATICA_JAVA)
    return correr(codigo, lambda tokens: AnaSinLR(tokens, gramatica))
