"""
Ventana de resultados del lexer en Python: tokens, símbolos y errores.

El botón "Siguiente" es independiente de las pestañas: está pensado para avanzar
a la siguiente etapa del pipeline (p. ej. análisis semántico) y simplemente
cierra el diálogo (accept()).

Uso:
    LexerWindow(parent, lexer.reporte()).exec()
"""

import sys
from typing import List

from PyQt6.QtWidgets import QApplication, QMessageBox

from dominio.fase1_lexico.modelo.token import Token
from dominio.fase1_lexico.modelo.simbolos import Simbolos
from dominio.fase1_lexico.modelo.error_lexico import ErrorLexico
from presentacion.comun.results_window import ResultsWindow, TablePage


# --------------------------------------------------------------------------- #
#  Interpretar lo que devuelva lexer.reporte()
# --------------------------------------------------------------------------- #
def _parse_reporte(reporte):
    """Acepta el resultado de ``lexer.reporte()`` en cualquiera de estas formas
    y siempre devuelve tres listas (nunca None), aunque vengan vacías:

    - un objeto con atributos ``.tokens`` / ``.simbolos`` / ``.errores``
      (namedtuple, dataclass, etc.)
    - un dict con claves ``"tokens"`` / ``"simbolos"`` / ``"errores"``
    - una tupla o lista de 3 elementos: (tokens, simbolos, errores)
    """
    if reporte is None:
        return [], [], []

    if isinstance(reporte, dict):
        tokens = reporte.get("tokens") or []
        simbolos = reporte.get("simbolos") or []
        errores = reporte.get("errores") or []
        return list(tokens), list(simbolos), list(errores)

    if isinstance(reporte, (tuple, list)) and len(reporte) == 3:
        tokens, simbolos, errores = reporte
        return list(tokens or []), list(simbolos or []), list(errores or [])

    if hasattr(reporte, "tokens") or hasattr(reporte, "simbolos") or hasattr(reporte, "errores"):
        tokens = getattr(reporte, "tokens", None) or []
        simbolos = getattr(reporte, "simbolos", None) or []
        errores = getattr(reporte, "errores", None) or []
        return list(tokens), list(simbolos), list(errores)

    raise TypeError(
        "LexerWindow no reconoce el formato de 'reporte'. Se esperaba un dict, "
        "una tupla/lista de 3 listas (tokens, simbolos, errores) o un objeto "
        "con esos atributos; se recibió: " + repr(type(reporte))
    )


# --------------------------------------------------------------------------- #
#  Ventana
# --------------------------------------------------------------------------- #
class LexerWindow(ResultsWindow):
    """
    ``reporte`` puede ser un dict, una tupla/lista de 3 listas
    (tokens, simbolos, errores) o un objeto con esos atributos.
    También se puede construir pasando las listas directamente:

        LexerWindow(self, tokens=tokens, simbolos=simbolos, errores=errores)

    Cualquiera de las listas puede venir vacía: esa pestaña muestra un mensaje
    en lugar de una tabla en blanco.
    """

    def __init__(
        self,
        parent=None,
        reporte=None,
        *,
        tokens: List[Token] = None,
        simbolos: List[Simbolos] = None,
        errores: List[ErrorLexico] = None,
        colors: dict = None,
    ):
        super().__init__(parent, title="Pythonizer — Lexer", colors=colors, footer_text="Siguiente")

        if tokens is None and simbolos is None and errores is None:
            tokens, simbolos, errores = _parse_reporte(reporte)
        else:
            tokens = list(tokens or [])
            simbolos = list(simbolos or [])
            errores = list(errores or [])

        self.page_tokens = TablePage(
            ["Token", "Lexema", "Línea", "Columna"], "No se generaron tokens.")
        self.page_simbolos = TablePage(
            ["Nombre", "Primera línea", "No. apariciones"], "No hay símbolos en la tabla.")
        self.page_errores = TablePage(
            ["Mensaje", "Lexema", "Línea", "Columna"], "No se encontraron errores léxicos.")
        self.set_pages([
            ("Tokens", self.page_tokens),
            ("Simbolos", self.page_simbolos),
            ("Errores", self.page_errores),
        ])

        self.set_data(tokens, simbolos, errores)

    def set_data(self, tokens: List[Token], simbolos: List[Simbolos], errores: List[ErrorLexico]):
        self.page_tokens.fill(
            (t.tipo_lexema, t.lexema, t.linea, t.columna) for t in tokens or [])
        self.page_simbolos.fill(
            (s.nombre, s.primera_linea, s.contador) for s in simbolos or [])
        self.page_errores.fill(
            (e.mensaje, e.lexema, e.linea, e.columna) for e in errores or [])

    def on_footer_clicked(self):
        QMessageBox.information(self, "Siguiente", "Aquí se avanzaría a la siguiente etapa del pipeline (p. ej. análisis semántico).")
        self.accept()


# --------------------------------------------------------------------------- #
#  Demo
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    demo_reporte = {
        "tokens": [
            Token("IDENTIFICADOR", "total", 1, 1),
            Token("OPERADOR", "=", 1, 7),
            Token("NUMERO", "42", 1, 9),
            Token("PUNTO_COMA", ";", 1, 11),
        ],
        "simbolos": [
            Simbolos("total", 1),
            Simbolos("contador", 3),
        ],
        "errores": [],  # ejemplo de lista vacía: debe mostrar el mensaje, no una tabla en blanco
    }

    app = QApplication(sys.argv)
    dialog = LexerWindow(None, demo_reporte)
    dialog.exec()
