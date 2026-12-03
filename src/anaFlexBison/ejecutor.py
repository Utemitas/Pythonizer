"""
Compila y ejecuta el analizador hecho con Flex y Bison, y lee sus resultados.

    analizar(codigo)                  -> análisis léxico y sintáctico (Bison)
    analizar(codigo, solo_lexer=True) -> únicamente análisis léxico (Flex)
    analizar_semantico_bison(codigo)  -> tokens, símbolos, traducción y errores

El ejecutable se genera en ``build/`` y solo se recompila si cambian lexer.l o
los archivos de gramática correspondientes. Cada análisis corre en una carpeta
temporal, porque los programas en C escriben sus resultados en la carpeta actual.
"""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import List, Tuple

CARPETA = os.path.dirname(os.path.abspath(__file__))
LEXER = os.path.join(CARPETA, "lexer.l")
PARSER = os.path.join(CARPETA, "parser.y")
BUILD = os.path.join(CARPETA, "build")
EJECUTABLE = os.path.join(BUILD, "analizador.exe" if os.name == "nt" else "analizador")
PARSER_SEMANTICO = os.path.join(CARPETA, "parser_semantico.y")
BUILD_SEMANTICO = os.path.join(BUILD, "semantico")
EJECUTABLE_SEMANTICO = os.path.join(
    BUILD_SEMANTICO, "analizador_semantico.exe" if os.name == "nt" else "analizador_semantico"
)
RESULTADOS_FLEXBISON_DIR = os.path.abspath(
    os.path.join(CARPETA, "..", "..", "Resultados", "Resultados_FLEXBISON")
)
_LIMITE_SEGUNDOS = 30

# 1   8   Válido   Produccion   | Descripcion   (la producción nunca contiene "| ")
_FILA_PARSER = re.compile(r"^(\d+)\s+(\d+)\s+(\S+)\s+(.*?)\s*\| (.*)$")
_ERRORES_LEXICOS = re.compile(r"^Errores lexicos\s*:\s*(\d+)")
_ERRORES_SINTACTICOS = re.compile(r"^Errores sintacticos\s*:\s*(\d+)")
_RESULTADO = re.compile(r"^Resultado:\s*(.*)$")


class ErrorFlexBison(Exception):
    """No se pudo compilar o ejecutar el analizador (no es un error del .java)."""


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


def _ejecutar(comando, cwd) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            comando, cwd=cwd, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=_LIMITE_SEGUNDOS,
        )
    except subprocess.TimeoutExpired as e:
        raise ErrorFlexBison(
            f"{os.path.basename(comando[0])} tardó más de {_LIMITE_SEGUNDOS} s y se detuvo."
        ) from e
    except OSError as e:
        raise ErrorFlexBison(f"No se pudo ejecutar {comando[0]}: {e}") from e


def _esta_actualizado() -> bool:
    if not os.path.exists(EJECUTABLE):
        return False
    return os.path.getmtime(EJECUTABLE) >= max(os.path.getmtime(LEXER), os.path.getmtime(PARSER))


def compilar() -> None:
    """Genera el ejecutable con bison, flex y gcc si hace falta."""
    if _esta_actualizado():
        return

    faltantes = [h for h in ("bison", "flex", "gcc") if shutil.which(h) is None]
    if faltantes:
        raise ErrorFlexBison(
            "Faltan herramientas para compilar el analizador: " + ", ".join(faltantes))

    os.makedirs(BUILD, exist_ok=True)
    pasos = (
        ["bison", "-d", "-o", "parser.tab.c", PARSER],
        ["flex", "-o", "lex.yy.c", LEXER],
        ["gcc", "-o", EJECUTABLE, "lex.yy.c", "parser.tab.c"],
    )
    for comando in pasos:
        proceso = _ejecutar(comando, BUILD)
        if proceso.returncode != 0:
            raise ErrorFlexBison(
                f"Falló {comando[0]}:\n{proceso.stderr or proceso.stdout}")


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
    parser = os.path.abspath(parser or PARSER)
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
    faltantes = [herramienta for herramienta in ("bison", "flex", "gcc")
                 if shutil.which(herramienta) is None]
    if faltantes:
        raise ErrorFlexBison(
            "Faltan herramientas para compilar el analizador: " + ", ".join(faltantes)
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

    pasos = (
        ["bison", "-d", "-o", nombre_parser, parser],
        ["flex", "-o", "lex.yy.c", lexer],
        [
            "gcc",
            *(["-DANALIZADOR_SEMANTICO"] if modo == "semantico_bison" else []),
            "-o", ejecutable, "lex.yy.c", nombre_parser,
        ],
    )
    for comando in pasos:
        proceso = _ejecutar(comando, carpeta_build)
        if proceso.returncode != 0:
            raise ErrorFlexBison(
                f"Falló {comando[0]} al compilar los archivos seleccionados:\n"
                f"{proceso.stderr or proceso.stdout}"
            )
    return ejecutable


def _compilar_semantico() -> None:
    fuentes = (LEXER, PARSER_SEMANTICO)
    if (
        os.path.exists(EJECUTABLE_SEMANTICO)
        and os.path.getmtime(EJECUTABLE_SEMANTICO)
        >= max(os.path.getmtime(ruta) for ruta in fuentes)
    ):
        return

    faltantes = [h for h in ("bison", "flex", "gcc") if shutil.which(h) is None]
    if faltantes:
        raise ErrorFlexBison(
            "Faltan herramientas para compilar el analizador semántico: "
            + ", ".join(faltantes)
        )

    os.makedirs(BUILD_SEMANTICO, exist_ok=True)
    pasos = (
        ["bison", "-d", "-o", "parser_semantico.tab.c", PARSER_SEMANTICO],
        ["flex", "-o", "lex.yy.c", LEXER],
        [
            "gcc", "-DANALIZADOR_SEMANTICO", "-o", EJECUTABLE_SEMANTICO,
            "lex.yy.c", "parser_semantico.tab.c",
        ],
    )
    for comando in pasos:
        proceso = _ejecutar(comando, BUILD_SEMANTICO)
        if proceso.returncode != 0:
            raise ErrorFlexBison(
                f"Falló {comando[0]} al compilar el analizador semántico:\n"
                f"{proceso.stderr or proceso.stdout}"
            )


def _leer_lineas(ruta: str, saltar: int) -> List[str]:
    if not os.path.exists(ruta):
        return []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        lineas = f.read().splitlines()
    return [l for l in lineas[saltar:] if l.strip()]


def _leer_tabla(ruta: str, columnas: int, saltar: int, libre: int = -1) -> List[Tuple[str, ...]]:
    """Lee un .txt separado por tabuladores. Un tabulador de más solo puede venir
    del texto de la columna ``libre`` (el lexema de una cadena, p. ej.), así que
    lo que sobre se vuelve a unir en esa columna."""
    libre = libre % columnas
    filas = []
    for linea in _leer_lineas(ruta, saltar):
        partes = linea.split("\t")
        sobran = len(partes) - columnas
        if sobran > 0:
            partes[libre:libre + sobran + 1] = ["\t".join(partes[libre:libre + sobran + 1])]
        partes += [""] * (columnas - len(partes))
        filas.append(tuple(p.strip() for p in partes))
    return filas


def _leer_parser(ruta: str, resultado: ResultadoFlexBison) -> bool:
    """Llena las filas y el resumen. Devuelve si el programa llegó a escribirlo."""
    terminado = False
    for linea in _leer_lineas(ruta, 0):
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


def analizar(
    codigo: str,
    solo_lexer: bool = False,
    ejecutable: str = None,
) -> ResultadoFlexBison:
    """Analiza el texto de ``codigo`` (incluye los cambios sin guardar del editor).

    Un programa con errores no lanza excepción: se reporta en el resultado.
    ``ErrorFlexBison`` significa que el analizador mismo no pudo correr."""
    if ejecutable:
        if not os.path.isfile(ejecutable):
            raise ErrorFlexBison(f"No se encontró el analizador compilado: {ejecutable}")
    else:
        compilar()

    with tempfile.TemporaryDirectory(prefix="pythonizer_") as carpeta:
        fuente = os.path.join(carpeta, "entrada.java")
        with open(fuente, "w", encoding="utf-8") as f:
            f.write(codigo)

        comando = [ejecutable or EJECUTABLE]
        comando += (["--solo-lexer"] if solo_lexer else []) + [fuente]
        proceso = _ejecutar(comando, carpeta)

        # con Bison, 1 también significa "el .java tiene errores sintácticos"
        if proceso.returncode not in (0, 1):
            raise ErrorFlexBison(
                f"El analizador terminó con código {proceso.returncode}.\n{proceso.stderr}")

        resultado = ResultadoFlexBison()
        if solo_lexer:
            if proceso.returncode != 0:
                raise ErrorFlexBison(proceso.stderr or "El analizador léxico falló.")
        elif not _leer_parser(os.path.join(carpeta, "parser.txt"), resultado):
            raise ErrorFlexBison(proceso.stderr or "El analizador no generó resultados.")

        resultado.aceptado = proceso.returncode == 0
        resultado.tokens = _leer_tabla(os.path.join(carpeta, "tokens.txt"), 4, 1, libre=2)
        resultado.errores = _leer_tabla(os.path.join(carpeta, "errores.txt"), 3, 1)
        resultado.simbolos = _leer_tabla(os.path.join(carpeta, "tabla_simbolos.txt"), 3, 2, libre=0)
        if solo_lexer:
            resultado.errores_lexicos = len(resultado.errores)
        return resultado


def analizar_semantico_bison(
    codigo: str,
    ejecutable: str = None,
    tipos: Tuple[str, ...] = (),
) -> ResultadoSemanticoBison:
    """Analiza Java con Bison, traduce a Python y devuelve las tablas generadas.

    ``tipos`` son las clases de otros archivos del proyecto: el léxico las
    necesita para reconocerlas como tipos."""
    if ejecutable:
        if not os.path.isfile(ejecutable):
            raise ErrorFlexBison(f"No se encontró el analizador compilado: {ejecutable}")
    else:
        _compilar_semantico()

    with tempfile.TemporaryDirectory(prefix="pythonizer_semantico_") as carpeta:
        fuente = os.path.join(carpeta, "entrada.java")
        with open(fuente, "w", encoding="utf-8") as archivo:
            archivo.write(codigo)
        if tipos:
            with open(os.path.join(carpeta, "tipos.txt"), "w", encoding="utf-8") as archivo:
                archivo.write("\n".join(tipos) + "\n")

        proceso = _ejecutar([ejecutable or EJECUTABLE_SEMANTICO, fuente], carpeta)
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
        resultado.tokens = _leer_tabla(os.path.join(carpeta, "tokens.txt"), 4, 1, libre=2)
        resultado.simbolos = _leer_tabla(
            os.path.join(carpeta, "tabla_semantica.txt"), 3, 1, libre=2
        )
        lexical = _leer_tabla(os.path.join(carpeta, "errores.txt"), 3, 1)
        semantic = _leer_tabla(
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
