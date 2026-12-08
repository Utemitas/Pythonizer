"""Tabla de análisis sintáctico ACCIÓN / IR_A."""

from aplicacion.fase2_sintactico import gramaticas
from dominio.fase2_sintactico.coleccion_canonica.coleccion import ColeccionCanonica
from dominio.fase2_sintactico.primeros_siguientes.primeros import Primeros
from dominio.fase2_sintactico.primeros_siguientes.siguientes import Siguientes
from dominio.fase2_sintactico.tabla_analisis.tabla_analisis import TablaAnalisis


def ejecutar(texto_gramatica: str) -> TablaAnalisis:
    gramatica = gramaticas.cargar_aumentada(texto_gramatica, "La tabla de análisis")
    primeros = Primeros(gramatica)
    primeros.calcular()
    siguientes = Siguientes(gramatica, primeros)
    siguientes.calcular()
    coleccion = ColeccionCanonica(gramatica).construir()
    return TablaAnalisis(gramatica, coleccion, siguientes).construir()
