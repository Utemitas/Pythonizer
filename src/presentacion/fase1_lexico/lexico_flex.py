"""
Ventana de resultados del analizador léxico hecho con Flex:
Tokens | Símbolos | Errores

    FlexWindow(None, lexico_flex.ejecutar(codigo), "P1.java").show()
"""

from typing import List, Tuple

from infraestructura.comun.flex_bison import ResultadoFlexBison
from presentacion.comun.results_window import ResultsWindow, TablePage


def titulo_ventana(herramienta: str, programa: str) -> str:
    titulo = f"Pythonizer — {herramienta}"
    return f"{titulo} — {programa}" if programa else titulo


def paginas_lexicas(resultado: ResultadoFlexBison) -> List[Tuple[str, TablePage]]:
    tokens = TablePage(["Línea", "Columna", "Lexema", "Token"], "No se generaron tokens.")
    simbolos = TablePage(
        ["Lexema", "Primera línea", "Cantidad"], "No hay símbolos en la tabla.")
    errores = TablePage(["Línea", "Columna", "Descripción"], "No se encontraron errores léxicos.")
    tokens.fill(resultado.tokens)
    simbolos.fill(resultado.simbolos)
    errores.fill(resultado.errores)
    return [("Tokens", tokens), ("Simbolos", simbolos), ("Errores", errores)]


class FlexWindow(ResultsWindow):
    def __init__(self, parent=None, resultado: ResultadoFlexBison = None,
                 programa: str = "", *, colors: dict = None):
        super().__init__(
            parent, title=titulo_ventana("Lexer con Flex", programa), colors=colors, size=(760, 520))
        self.set_pages(paginas_lexicas(resultado or ResultadoFlexBison()))
