"""Análisis semántico y traducción a Python con el analizador generado por Bison."""

import os
import tempfile
from dataclasses import dataclass, field
from typing import List, Tuple

from infraestructura.comun.flex_bison import (
    ErrorFlexBison, ejecutar, leer_tabla, leer_tokens, preparar,
)
from rutas import LEXER_FLEX, PARSER_SEMANTICO


@dataclass
class ResultadoSemanticoBison:
    tokens: List[Tuple[str, ...]] = field(default_factory=list)
    simbolos: List[Tuple[str, ...]] = field(default_factory=list)
    traduccion: str = ""
    errores: List[Tuple[str, ...]] = field(default_factory=list)
    errores_lexicos: int = 0
    errores_semanticos: int = 0
    errores_sintacticos: int = 0
    aceptado: bool = False


def analizar_semantico_bison(
    codigo: str,
    ejecutable: str = None,
    tipos: Tuple[str, ...] = (),
) -> ResultadoSemanticoBison:
    """Analiza Java con Bison, traduce a Python y devuelve las tablas generadas.

    ``tipos`` son las clases de otros archivos del proyecto: el léxico las
    necesita para reconocerlas como tipos."""
    ejecutable = preparar(ejecutable, LEXER_FLEX, PARSER_SEMANTICO, "semantico_bison")
    with tempfile.TemporaryDirectory(prefix="pythonizer_semantico_") as carpeta:
        fuente = os.path.join(carpeta, "entrada.java")
        with open(fuente, "w", encoding="utf-8") as archivo:
            archivo.write(codigo)
        if tipos:
            with open(os.path.join(carpeta, "tipos.txt"), "w", encoding="utf-8") as archivo:
                archivo.write("\n".join(tipos) + "\n")

        proceso = ejecutar([ejecutable, fuente], carpeta)
        if proceso.returncode not in (0, 1):
            raise ErrorFlexBison(
                f"El analizador semántico terminó con código {proceso.returncode}.\n"
                f"{proceso.stderr}"
            )

        archivos_esperados = (
            "tokens.txt",
            "tabla_semantica.txt",
            "errores.txt",
            "errores_semanticos.txt",
            "traduccion.py",
        )
        faltantes = [
            nombre for nombre in archivos_esperados
            if not os.path.isfile(os.path.join(carpeta, nombre))
        ]
        if faltantes:
            raise ErrorFlexBison(
                "El analizador semántico no generó estos resultados: "
                + ", ".join(faltantes)
            )

        resultado = ResultadoSemanticoBison()
        resultado.tokens = leer_tokens(carpeta)
        resultado.simbolos = leer_tabla(
            os.path.join(carpeta, "tabla_semantica.txt"), 3, 1, libre=2
        )
        lexical = leer_tabla(os.path.join(carpeta, "errores.txt"), 3, 1)
        semantic = leer_tabla(
            os.path.join(carpeta, "errores_semanticos.txt"), 4, 1, libre=3
        )
        resultado.errores.extend(("Léxico", linea, columna, descripcion)
                                 for linea, columna, descripcion in lexical)
        resultado.errores.extend(semantic)
        resultado.errores_lexicos = len(lexical)
        resultado.errores_semanticos = sum(
            error[0] == "Semántico" for error in semantic
        )
        resultado.errores_sintacticos = sum(
            error[0] == "Sintáctico" for error in semantic
        )
        traduccion = os.path.join(carpeta, "traduccion.py")
        with open(traduccion, encoding="utf-8", errors="replace") as archivo:
            resultado.traduccion = archivo.read()
        resultado.aceptado = proceso.returncode == 0
        return resultado
