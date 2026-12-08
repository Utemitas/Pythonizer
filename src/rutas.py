"""Rutas del proyecto. Ningún otro módulo calcula ubicaciones a partir de __file__."""

import os

SRC = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(SRC)

TESTS = os.path.join(RAIZ, "tests")
RESULTADOS = os.path.join(RAIZ, "Resultados")
RESULTADOS_COMPILADOR = os.path.join(RESULTADOS, "Resultados_Compilador")
RESULTADOS_FLEXBISON = os.path.join(RESULTADOS, "Resultados_FLEXBISON")

_DOMINIO = os.path.join(SRC, "dominio")
LEXER_FLEX = os.path.join(_DOMINIO, "fase1_lexico", "flex", "lexer.l")
PARSER_BISON = os.path.join(_DOMINIO, "fase2_sintactico", "bison", "parser.y")
PARSER_SEMANTICO = os.path.join(_DOMINIO, "fase3_semantico", "bison", "parser_semantico.y")
GRAMATICA_JAVA = os.path.join(_DOMINIO, "fase2_sintactico", "gramatica", "GramaticaJava.txt")
ACCIONES_JAVA = os.path.join(_DOMINIO, "fase3_semantico", "java_python", "AccionesJava.txt")

# ejecutables que se generan con flex, bison y gcc (ignorados por git)
BUILD = os.path.join(SRC, "infraestructura", "build")
