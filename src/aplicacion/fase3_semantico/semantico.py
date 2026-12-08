"""Analizador sintáctico-semántico LR: gramática + acciones + programa."""

from aplicacion.errores import ErrorDeEntrada
from aplicacion.fase2_sintactico import gramaticas
from aplicacion.fase2_sintactico.sintactico_lr import ResultadoLR, correr
from dominio.fase3_semantico.esquema_traduccion import (
    AnaSemLR, ErrorAccionSemantica, TablaAcciones,
)


def ejecutar(texto_gramatica: str, texto_acciones: str, codigo: str) -> ResultadoLR:
    gramatica = gramaticas.cargar_aumentada(texto_gramatica, "El análisis semántico LR")
    try:
        acciones = TablaAcciones(gramatica).cargar_desde_texto(texto_acciones)
    except ErrorAccionSemantica as error:
        raise ErrorDeEntrada("Acciones semánticas inválidas", str(error)) from error
    return correr(codigo, lambda tokens: AnaSemLR(tokens, gramatica, acciones))
