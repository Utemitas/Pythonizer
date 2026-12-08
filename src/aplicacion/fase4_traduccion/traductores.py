"""Adapta los dos backends Java → Python a la traducción por proyecto."""

from typing import Tuple

from infraestructura.fase3_semantico.bison import analizar_semantico_bison
from dominio.fase1_lexico.afd.lexer import Lexer
from dominio.fase3_semantico.esquema_traduccion import AnaSemLR, TablaAcciones
from dominio.fase2_sintactico.gramatica.gramatica import Gramatica
from aplicacion.fase4_traduccion.proyecto import Traduccion
from dominio.fase3_semantico.java_python import traduccion_java  # noqa: F401 (registra las funciones)
from rutas import ACCIONES_JAVA, GRAMATICA_JAVA


def nombre_lr(nombre: str) -> str:
    """Como ``identificador_python`` del backend LR."""
    return nombre.replace("$", "").replace("_", "") or "var"


def nombre_bison(nombre: str) -> str:
    """Como ``identificador_python`` del backend Bison."""
    return nombre.replace("$", "_")


class TraductorLR:
    def __init__(self):
        self.gramatica = Gramatica()
        self.gramatica.cargar_desde_txt(GRAMATICA_JAVA)
        self.acciones = TablaAcciones(self.gramatica).cargar_desde_txt(
            ACCIONES_JAVA)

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
