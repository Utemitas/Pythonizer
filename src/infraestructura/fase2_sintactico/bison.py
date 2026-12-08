"""Análisis sintáctico con el analizador generado por Bison."""

import os
import re
import tempfile

from infraestructura.comun.flex_bison import (
    ErrorFlexBison, ResultadoFlexBison, ejecutar, leer_lineas, preparar,
)
from infraestructura.fase1_lexico.flex import leer_tablas_lexicas
from rutas import LEXER_FLEX, PARSER_BISON

# 1   8   Válido   Produccion   | Descripcion   (la producción nunca contiene "| ")
_FILA_PARSER = re.compile(r"^(\d+)\s+(\d+)\s+(\S+)\s+(.*?)\s*\| (.*)$")
_ERRORES_LEXICOS = re.compile(r"^Errores lexicos\s*:\s*(\d+)")
_ERRORES_SINTACTICOS = re.compile(r"^Errores sintacticos\s*:\s*(\d+)")
_RESULTADO = re.compile(r"^Resultado:\s*(.*)$")


def _leer_parser(ruta: str, resultado: ResultadoFlexBison) -> bool:
    """Llena las filas y el resumen. Devuelve si el programa llegó a escribirlo."""
    terminado = False
    for linea in leer_lineas(ruta, 0):
        fila = _FILA_PARSER.match(linea)
        if fila:
            resultado.sintaxis.append(tuple(c.strip() for c in fila.groups()))
            continue
        lexicos = _ERRORES_LEXICOS.match(linea)
        sintacticos = _ERRORES_SINTACTICOS.match(linea)
        final = _RESULTADO.match(linea)
        if lexicos:
            resultado.errores_lexicos = int(lexicos.group(1))
        elif sintacticos:
            resultado.errores_sintacticos = int(sintacticos.group(1))
        elif final:
            resultado.resumen = final.group(1)
            terminado = True
    return terminado


def analizar_sintactico(codigo: str, ejecutable: str = None) -> ResultadoFlexBison:
    """Analiza ``codigo`` con Flex y Bison. Un programa con errores no lanza
    excepción: se reporta en el resultado."""
    ejecutable = preparar(ejecutable, LEXER_FLEX, PARSER_BISON, "bison")
    with tempfile.TemporaryDirectory(prefix="pythonizer_") as carpeta:
        fuente = os.path.join(carpeta, "entrada.java")
        with open(fuente, "w", encoding="utf-8") as archivo:
            archivo.write(codigo)
        proceso = ejecutar([ejecutable, fuente], carpeta)
        # 1 también significa "el .java tiene errores sintácticos"
        if proceso.returncode not in (0, 1):
            raise ErrorFlexBison(
                f"El analizador terminó con código {proceso.returncode}.\n{proceso.stderr}")
        resultado = ResultadoFlexBison(aceptado=proceso.returncode == 0)
        if not _leer_parser(os.path.join(carpeta, "parser.txt"), resultado):
            raise ErrorFlexBison(proceso.stderr or "El analizador no generó resultados.")
        leer_tablas_lexicas(carpeta, resultado)
        return resultado
