"""
Ventana de resultados del analizador sintáctico hecho con Bison:
Análisis sintáctico | Tokens | Símbolos | Errores

    BisonWindow(None, sintactico_bison.ejecutar(codigo), "P1.java").show()
"""

import re
from typing import List

from PyQt6.QtWidgets import QHeaderView

from infraestructura.comun.flex_bison import ResultadoFlexBison
from presentacion.comun.editor_widget import Diagnostico
from presentacion.comun.results_window import ResultsWindow, TablePage
from presentacion.fase1_lexico.lexico_flex import paginas_lexicas, titulo_ventana

_LEXEMA_LEXICO = re.compile(r"simbolo '(.+)' no definido")
_LEXEMA_SINTACTICO = re.compile(r"\(lexema '(.+)'\)$")


def diagnosticos(resultado: ResultadoFlexBison) -> List[Diagnostico]:
    """Errores léxicos y sintácticos para marcarlos en el editor."""
    salida = []
    filas = [(l, c, d, _LEXEMA_LEXICO) for l, c, d in resultado.errores]
    filas += [(l, c, d, _LEXEMA_SINTACTICO)
              for l, c, estatus, _, d in resultado.sintaxis if estatus == "ERROR"]
    for linea, columna, descripcion, patron in filas:
        lexema = patron.search(descripcion)
        salida.append(Diagnostico(
            int(linea), int(columna), descripcion, len(lexema.group(1)) if lexema else 1))
    return salida


class BisonWindow(ResultsWindow):
    def __init__(self, parent=None, resultado: ResultadoFlexBison = None,
                 programa: str = "", *, colors: dict = None):
        super().__init__(
            parent, title=titulo_ventana("Gramática con Bison", programa), colors=colors,
            size=(960, 600), min_size=(560, 400),
        )
        resultado = resultado or ResultadoFlexBison()

        self.page_sintaxis = TablePage(
            ["Línea", "Columna", "Estatus", "Descripción", "Producción"],
            "El analizador no reportó construcciones.",
        )
        t = self.page_sintaxis.table
        t.setWordWrap(False)
        header = t.horizontalHeader()
        # las producciones son largas: se ven completas con el scroll horizontal
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)

        banner = self.make_banner(self._texto_resultado(resultado, programa), resultado.aceptado)
        self.set_pages(
            [("Sintáctico", self.page_sintaxis)] + paginas_lexicas(resultado),
            header=banner,
        )

        # la descripción va antes que la producción: ahí se lee el mensaje de error
        self.page_sintaxis.fill(
            (linea, columna, estatus, descripcion, produccion)
            for linea, columna, estatus, produccion, descripcion in resultado.sintaxis
        )
        for fila, datos in enumerate(resultado.sintaxis):
            if datos[2] == "ERROR":
                self.page_sintaxis.bold_row(fila)

    @staticmethod
    def _texto_resultado(resultado: ResultadoFlexBison, programa: str) -> str:
        marca = "✓" if resultado.aceptado else "✗"
        nombre = f"{programa}: " if programa else ""
        return (
            f"{marca}  {nombre}{resultado.resumen} "
            f"({resultado.errores_sintacticos} error(es) sintáctico(s), "
            f"{resultado.errores_lexicos} léxico(s))."
        )
