"""
Lo que comparten los analizadores hechos con Flex y Bison: compilarlos, correrlos
y leer las tablas que escriben.

Los ejecutables se generan en ``infraestructura/build`` y solo se recompilan si
cambian sus fuentes. Cada análisis corre en una carpeta temporal, porque los
programas en C escriben sus resultados en la carpeta actual.
"""

import ctypes
import hashlib
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from typing import List, Tuple

from rutas import BUILD, PARSER_BISON

_LIMITE_SEGUNDOS = 30


class ErrorFlexBison(Exception):
    """No se pudo compilar o ejecutar el analizador (no es un error del .java)."""


def _ruta_corta_windows(ruta: str) -> str:
    """Evita que las versiones antiguas de Bison/GnuWin32 partan su ruta al
    invocar m4 cuando el directorio de instalación contiene espacios."""
    from ctypes import wintypes

    get_short_path = ctypes.windll.kernel32.GetShortPathNameW
    get_short_path.argtypes = (
        wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD,
    )
    get_short_path.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)
    longitud = get_short_path(os.path.abspath(ruta), buffer, len(buffer))
    if not longitud or longitud >= len(buffer):
        raise ErrorFlexBison(
            f"No se pudo resolver la ruta corta de los archivos de Bison: {ruta}"
        )
    ruta_corta = buffer.value
    if any(caracter.isspace() for caracter in ruta_corta):
        raise ErrorFlexBison(
            "La instalación de Bison está en una ruta con espacios y Windows no "
            f"proporcionó una ruta corta compatible: {ruta}"
        )
    return ruta_corta


def _entorno_bison():
    """Prepara el entorno para el Bison instalado, sin sustituir el ejecutable."""
    if os.name != "nt":
        return None

    entorno = os.environ.copy()
    directorio = entorno.get("BISON_PKGDATADIR")
    if not directorio:
        bison = shutil.which("bison")
        if not bison:
            return None
        try:
            proceso = subprocess.run(
                [bison, "--print-datadir"], capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=_LIMITE_SEGUNDOS,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise ErrorFlexBison(
                f"No se pudo consultar la ubicación de los archivos de Bison: {error}"
            ) from error
        if proceso.returncode != 0 or not proceso.stdout.strip():
            raise ErrorFlexBison(
                "Bison no pudo indicar dónde están sus archivos de soporte:\n"
                f"{proceso.stderr or proceso.stdout}"
            )
        directorio = proceso.stdout.strip()

    if any(caracter.isspace() for caracter in directorio):
        entorno["BISON_PKGDATADIR"] = _ruta_corta_windows(directorio)
        return entorno
    return None


@dataclass
class ResultadoFlexBison:
    tokens: List[Tuple[str, ...]] = field(default_factory=list)      # línea, columna, lexema, token
    simbolos: List[Tuple[str, ...]] = field(default_factory=list)    # lexema, primera línea, cantidad
    errores: List[Tuple[str, ...]] = field(default_factory=list)     # línea, columna, descripción
    sintaxis: List[Tuple[str, ...]] = field(default_factory=list)    # línea, columna, estatus, producción, descripción
    aceptado: bool = False
    errores_lexicos: int = 0
    errores_sintacticos: int = 0
    resumen: str = ""


def ejecutar(comando, cwd, env=None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            comando, cwd=cwd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=_LIMITE_SEGUNDOS,
            env=env,
        )
    except subprocess.TimeoutExpired as e:
        raise ErrorFlexBison(
            f"{os.path.basename(comando[0])} tardó más de {_LIMITE_SEGUNDOS} s y se detuvo."
        ) from e
    except OSError as e:
        raise ErrorFlexBison(f"No se pudo ejecutar {comando[0]}: {e}") from e


def preparar(ejecutable: str, lexer: str, parser: str, modo: str) -> str:
    """El analizador que se va a correr: el que eligió el usuario o, si no eligió
    ninguno, el del proyecto."""
    if not ejecutable:
        return compilar_fuentes(lexer, parser, modo)
    if not os.path.isfile(ejecutable):
        raise ErrorFlexBison(f"No se encontró el analizador compilado: {ejecutable}")
    return ejecutable


def compilar_fuentes(
    lexer: str,
    parser: str = None,
    modo: str = "bison",
    lexer_codigo: str = None,
    parser_codigo: str = None,
) -> str:
    """Compila las fuentes seleccionadas y devuelve la ruta del ejecutable."""
    if modo not in ("flex", "bison", "semantico_bison"):
        raise ErrorFlexBison(f"Tipo de compilación no reconocido: {modo}")

    lexer = os.path.abspath(lexer)
    parser = os.path.abspath(parser or PARSER_BISON)
    for ruta, etiqueta in ((lexer, "Flex"), (parser, "Bison")):
        if not os.path.isfile(ruta):
            raise ErrorFlexBison(f"No se encontró el archivo de {etiqueta}: {ruta}")

    contenido = f"{modo}\0{lexer}\0{parser}\0{lexer_codigo or ''}\0{parser_codigo or ''}"
    clave = hashlib.sha256(contenido.encode("utf-8")).hexdigest()[:16]
    carpeta_build = os.path.join(BUILD, "seleccionados", clave)
    nombre_parser = (
        "parser_semantico.tab.c" if modo == "semantico_bison" else "parser.tab.c"
    )
    ejecutable = os.path.join(
        carpeta_build,
        "analizador.exe" if os.name == "nt" else "analizador",
    )
    os.makedirs(carpeta_build, exist_ok=True)
    if lexer_codigo is not None:
        lexer = os.path.join(carpeta_build, "seleccionado.l")
        with open(lexer, "w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(lexer_codigo)
    if parser_codigo is not None:
        parser = os.path.join(carpeta_build, "seleccionado.y")
        with open(parser, "w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(parser_codigo)
    if os.path.isfile(ejecutable) and os.path.getmtime(ejecutable) >= max(
        os.path.getmtime(lexer), os.path.getmtime(parser)
    ):
        return ejecutable

    faltantes = [herramienta for herramienta in ("bison", "flex", "gcc")
                 if shutil.which(herramienta) is None]
    if faltantes:
        raise ErrorFlexBison(
            "Faltan herramientas para compilar el analizador: " + ", ".join(faltantes)
        )

    pasos = (
        ["bison", "-d", "-o", nombre_parser, parser],
        ["flex", "-olex.yy.c", lexer],
        [
            "gcc",
            *(["-DANALIZADOR_SEMANTICO"] if modo == "semantico_bison" else []),
            "-o", ejecutable, "lex.yy.c", nombre_parser,
        ],
    )
    entorno_bison = _entorno_bison()
    for comando in pasos:
        proceso = ejecutar(
            comando, carpeta_build,
            env=entorno_bison if comando[0] == "bison" else None,
        )
        if proceso.returncode != 0:
            raise ErrorFlexBison(
                f"Falló {comando[0]} al compilar los archivos seleccionados:\n"
                f"{proceso.stderr or proceso.stdout}"
            )
    return ejecutable


def leer_lineas(ruta: str, saltar: int) -> List[str]:
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        lineas = f.read().splitlines()
    return [l for l in lineas[saltar:] if l.strip()]


def leer_tabla(ruta: str, columnas: int, saltar: int, libre: int = -1) -> List[Tuple[str, ...]]:
    """Lee un .txt separado por tabuladores. Un tabulador de más solo puede venir
    del texto de la columna ``libre`` (el lexema de una cadena, p. ej.), así que
    lo que sobre se vuelve a unir en esa columna."""
    libre = libre % columnas
    filas = []
    for linea in leer_lineas(ruta, saltar):
        partes = linea.split("\t")
        sobran = len(partes) - columnas
        if sobran > 0:
            partes[libre:libre + sobran + 1] = ["\t".join(partes[libre:libre + sobran + 1])]
        partes += [""] * (columnas - len(partes))
        filas.append(tuple(p.strip() for p in partes))
    return filas


def leer_tokens(carpeta: str) -> List[Tuple[str, ...]]:
    """La tira de tokens. Flex escribe solo el tipo de las cadenas y caracteres
    (su lexema puede traer tabuladores); aquí se les agrega su valor léxico."""
    return [
        (linea, columna, lexema,
         f"{token}.{lexema}" if token in ("cadena", "caracter") else token)
        for linea, columna, lexema, token in leer_tabla(
            os.path.join(carpeta, "tokens.txt"), 4, 1, libre=2)
    ]
