"""
Ventana de resultados del analizador sintáctico (gramáticas .txt).

Muestra los conjuntos Primeros y Siguientes de cada no terminal.

Uso:
    GramaticaWindow(None, primeros, siguientes, orden).show()
"""

from typing import Dict, List, Optional, Set

from PyQt6.QtWidgets import QHeaderView

from presentacion.comun.results_window import ResultsWindow, TablePage


def _formatear(conjunto: Set[str]) -> str:
    """{ a, b, ε } con ε y $ al final para que se lea mejor."""
    elementos = sorted(conjunto, key=lambda s: (s in ("ε", "$"), s))
    return "{ " + ", ".join(elementos) + " }" if elementos else "{ }"


def _llenar(page: TablePage, orden: List[str], datos: Dict[str, Set[str]]):
    page.fill((nt, _formatear(datos.get(nt, set()))) for nt in orden)
    # la primera columna ocupa solo lo necesario; la de conjuntos se estira
    page.table.horizontalHeader().setSectionResizeMode(
        0, QHeaderView.ResizeMode.ResizeToContents
    )


class GramaticaWindow(ResultsWindow):
    def __init__(
        self,
        parent=None,
        primeros: Optional[Dict[str, Set[str]]] = None,
        siguientes: Optional[Dict[str, Set[str]]] = None,
        orden: Optional[List[str]] = None,
        *,
        colors: dict = None,
    ):
        super().__init__(parent, title="Pythonizer — Gramática", colors=colors)
        primeros = primeros or {}
        siguientes = siguientes or {}
        orden = list(orden) if orden is not None else sorted(primeros)

        self.page_primeros = TablePage(
            ["No terminal", "Primeros"], "La gramática no tiene no terminales.")
        self.page_siguientes = TablePage(
            ["No terminal", "Siguientes"], "La gramática no tiene no terminales.")
        self.set_pages([
            ("Primeros", self.page_primeros),
            ("Siguientes", self.page_siguientes),
        ])

        _llenar(self.page_primeros, orden, primeros)
        _llenar(self.page_siguientes, orden, siguientes)
