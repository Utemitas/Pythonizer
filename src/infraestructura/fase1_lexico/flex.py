"""Análisis léxico con el analizador generado por Flex."""

import os
import tempfile

from infraestructura.comun.flex_bison import (
    ErrorFlexBison, ResultadoFlexBison, ejecutar, leer_tabla, leer_tokens, preparar,
)
from rutas import LEXER_FLEX, PARSER_BISON


def leer_tablas_lexicas(carpeta: str, resultado: ResultadoFlexBison) -> None:
    resultado.tokens = leer_tokens(carpeta)
    resultado.errores = leer_tabla(os.path.join(carpeta, "errores.txt"), 3, 1)
    resultado.simbolos = leer_tabla(os.path.join(carpeta, "tabla_simbolos.txt"), 3, 2, libre=0)


def analizar_lexico(codigo: str, ejecutable: str = None) -> ResultadoFlexBison:
    """Tokens, símbolos y errores léxicos de ``codigo``. ``ErrorFlexBison``
    significa que el analizador mismo no pudo correr."""
    ejecutable = preparar(ejecutable, LEXER_FLEX, PARSER_BISON, "flex")
    with tempfile.TemporaryDirectory(prefix="pythonizer_") as carpeta:
        fuente = os.path.join(carpeta, "entrada.java")
        with open(fuente, "w", encoding="utf-8") as archivo:
            archivo.write(codigo)
        proceso = ejecutar([ejecutable, "--solo-lexer", fuente], carpeta)
        if proceso.returncode != 0:
            raise ErrorFlexBison(proceso.stderr or "El analizador léxico falló.")
        resultado = ResultadoFlexBison(aceptado=True)
        leer_tablas_lexicas(carpeta, resultado)
        resultado.errores_lexicos = len(resultado.errores)
        return resultado
