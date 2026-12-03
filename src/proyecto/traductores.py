"""Adapta los dos backends Java → Python a la traducción por proyecto."""

import os
from typing import Tuple

from anaFlexBison.ejecutor import analizar_semantico_bison
from anaLEX.motor.lexer import Lexer
from anaSINanaSEM.anaSem import AnaSemLR, TablaAcciones
from anaSINanaSEM.gramatica import Gramatica
from proyecto.proyecto import Traduccion

_CARPETA_JAVA = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "anaSINanaSEM", "Gramatica Java")


def nombre_lr(nombre: str) -> str:
    """Como ``identificador_python`` del backend LR."""
    return nombre.replace("$", "").replace("_", "") or "var"


def nombre_bison(nombre: str) -> str:
    """Como ``identificador_python`` del backend Bison."""
    return nombre.replace("$", "_")


class TraductorLR:
    def __init__(self):
        self.gramatica = Gramatica()
        self.gramatica.cargar_desde_txt(os.path.join(_CARPETA_JAVA, "GramaticaJava.txt"))
        self.acciones = TablaAcciones(self.gramatica).cargar_desde_txt(
            os.path.join(_CARPETA_JAVA, "AccionesJava.txt"))

    def __call__(self, codigo: str, tipos: Tuple[str, ...] = ()) -> Traduccion:
        lexer = Lexer()
        tokens = lexer.lexerFuente(codigo)
        errores = [(e.linea, e.columna, f"{e.mensaje}: {e.lexema}") for e in lexer.tablaErrores]
        analizador = AnaSemLR(tokens, self.gramatica, self.acciones)
        try:
            aceptada = analizador.analizar(mostrar=False)
        except SyntaxError as error:
            reales = [t for t in tokens if t.tipo != "EOF"]
            faltaban = len(analizador.hist_entrada[-1]) if analizador.hist_entrada else 1
            indice = min(max(len(reales) + 1 - faltaban, 0), len(reales) - 1)
            token = reales[indice] if reales else None
            errores.append((token.linea if token else 0, token.columna if token else 0, str(error)))
            return Traduccion(False, "", errores)
        python = analizador.traduccion
        return Traduccion(aceptada and not errores,
                          python if isinstance(python, str) else "", errores)


class TraductorBison:
    def __init__(self, ejecutable: str = None):
        self.ejecutable = ejecutable

    def __call__(self, codigo: str, tipos: Tuple[str, ...] = ()) -> Traduccion:
        resultado = analizar_semantico_bison(codigo, ejecutable=self.ejecutable, tipos=tipos)
        errores = [(int(linea), int(columna), f"{tipo}: {descripcion}")
                   for tipo, linea, columna, descripcion in resultado.errores]
        return Traduccion(resultado.aceptado, resultado.traduccion, errores)
