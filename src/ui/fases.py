"""
Catálogo de fases del compilador y de los algoritmos de cada una.

Cada algoritmo declara las entradas que necesita (programa fuente, gramática,
acciones semánticas) y la carpeta de pruebas de donde salen esos archivos.
La interfaz (menús, paleta F5 y diálogo de entradas) se construye solo a
partir de este catálogo: para agregar un algoritmo basta con añadirlo aquí y
registrar su función en MainWindow._ejecutores.
"""

import os
from dataclasses import dataclass
from typing import Optional, Tuple


# Carpeta de pruebas del proyecto: ../tests relativo a src/
TESTS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..", "tests"))
ANALIZADOR_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "anaFlexBison"))


@dataclass(frozen=True)
class Entrada:
    clave: str                       # nombre con el que la recibe el ejecutor
    etiqueta: str                    # texto que ve el usuario
    extensiones: Tuple[str, ...]     # (".java",), (".txt",)
    rol: Optional[str] = None        # rol de archivos_prueba.clasificar (G1 / AccionesG1 / P1G1)
    archivo_predeterminado: Optional[str] = None


@dataclass(frozen=True)
class Algoritmo:
    id: str
    nombre: str
    descripcion: str
    carpeta: str                     # relativa a tests/
    entradas: Tuple[Entrada, ...]
    compilacion: Optional[str] = None

    @property
    def carpeta_abs(self) -> str:
        return os.path.join(TESTS_DIR, self.carpeta)


@dataclass(frozen=True)
class Fase:
    numero: int
    nombre: str
    algoritmos: Tuple[Algoritmo, ...]

    @property
    def titulo(self) -> str:
        return f"Fase {self.numero} · {self.nombre}"


_PROGRAMA_JAVA = Entrada("programa", "Programa fuente (.java)", (".java",))
_GRAMATICA = Entrada("gramatica", "Gramática (.txt)", (".txt",), rol="gramatica")
_LEXER_FLEX = Entrada(
    "lexer", "Analizador léxico Flex (.l)", (".l",),
    archivo_predeterminado=os.path.join(ANALIZADOR_DIR, "lexer.l"),
)
_PARSER_BISON = Entrada(
    "parser", "Analizador sintáctico Bison (.y)", (".y",),
    archivo_predeterminado=os.path.join(ANALIZADOR_DIR, "parser.y"),
)
_PARSER_SEMANTICO_BISON = Entrada(
    "parser", "Analizador semántico Bison (.y)", (".y",),
    archivo_predeterminado=os.path.join(ANALIZADOR_DIR, "parser_semantico.y"),
)


FASES: Tuple[Fase, ...] = (
    Fase(1, "Análisis léxico", (
        Algoritmo(
            "lexico_afd", "Analizador léxico (AFD)",
            "Reconoce los tokens del programa fuente con el autómata finito "
            "determinista propio y genera las tablas de tokens, símbolos y errores.",
            "Java", (_PROGRAMA_JAVA,),
        ),
        Algoritmo(
            "lexico_flex", "Analizador léxico con Flex",
            "Reconoce los tokens del programa fuente con el analizador generado por Flex.",
            "FlexBison", (_LEXER_FLEX, _PROGRAMA_JAVA), compilacion="flex",
        ),
    )),
    Fase(2, "Análisis sintáctico", (
        Algoritmo(
            "primeros_siguientes", "Primeros y Siguientes",
            "Calcula los conjuntos PRIMEROS y SIGUIENTES de cada no terminal.",
            "Primeros_Siguientes", (_GRAMATICA,),
        ),
        Algoritmo(
            "coleccion_canonica", "Colección canónica LR(0)",
            "Construye los estados LR(0) de una gramática aumentada (S' → S $).",
            "coleccion_canonica", (_GRAMATICA,),
        ),
        Algoritmo(
            "tabla_analisis", "Tabla de análisis sintáctico",
            "Construye la tabla ACCIÓN / IR_A de una gramática aumentada.",
            "Tabla_AS", (_GRAMATICA,),
        ),
        Algoritmo(
            "sintactico_lr", "Analizador sintáctico LR",
            "Analiza un programa fuente con una gramática dada y muestra la traza de la pila.",
            "Analizador_Sintactico",
            (_GRAMATICA, Entrada("programa", "Programa fuente (.java)", (".java",))),
        ),
        Algoritmo(
            "sintactico_bison", "Analizador sintáctico con Bison",
            "Analiza el programa fuente con el analizador generado por Bison.",
            "FlexBison", (_LEXER_FLEX, _PARSER_BISON, _PROGRAMA_JAVA),
            compilacion="bison",
        ),
        Algoritmo(
            "sintactico_final", "Analizador sintáctico final (Java)",
            "Analiza el programa fuente con la gramática de Java del proyecto.",
            "Analizador_Sintactico_Final", (_PROGRAMA_JAVA,),
        ),
    )),
    Fase(3, "Análisis semántico", (
        Algoritmo(
            "semantico", "Analizador semántico (esquema de traducción)",
            "Evalúa las acciones semánticas de una gramática sobre un programa fuente.",
            "Analizador_Semantico",
            (
                _GRAMATICA,
                Entrada("acciones", "Acciones semánticas (.txt)", (".txt",), rol="acciones"),
                Entrada("programa", "Programa fuente (.txt)", (".txt",), rol="programa"),
            ),
        ),
        Algoritmo(
            "semantico_final", "Analizador semántico final (Java → Python)",
            "Comprueba tipos, construye la tabla de símbolos y traduce el programa a Python.",
            "Analizador_Semantico_Final", (_PROGRAMA_JAVA,),
        ),
        Algoritmo(
            "semantico_bison", "Analizador semántico con Bison (Java → Python)",
            "Genera la tira de tokens, la tabla de símbolos, la traducción a Python y los errores.",
            "Analizador_Semantico_Final",
            (_LEXER_FLEX, _PARSER_SEMANTICO_BISON, _PROGRAMA_JAVA),
            compilacion="semantico_bison",
        ),
    )),
)
