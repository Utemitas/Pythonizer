"""
Ventana genérica con UNA tabla, para mostrar el resultado de un algoritmo
(Primeros, Siguientes, lista de producciones...). Reutiliza TablePage y la hoja
de estilos de show_tables.py, así se ve igual que la ventana del lexer.

Uso:
    TableWindow(None, "Primeros", ["No terminal", "Primeros"], filas).show()

``filas`` es una lista de listas/tuplas de texto, una por fila.
"""

from typing import List, Sequence

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFrame, QTableWidgetItem, QHeaderView,
)
from PyQt6.QtCore import Qt

from ui.settings import AppSettings, with_defaults
from ui.show_tables import TablePage, build_results_stylesheet


class TableWindow(QDialog):
    def __init__(
        self,
        parent=None,
        titulo: str = "",
        encabezados: Sequence[str] = (),
        filas: Sequence[Sequence[str]] = (),
        vacio: str = "No hay datos para mostrar.",
        colors: dict = None,
    ):
        super().__init__(parent)
        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()

        self.setWindowTitle(f"Pythonizer — {titulo}" if titulo else "Pythonizer")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.resize(640, 420)
        self.setMinimumSize(420, 300)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        workspace = QFrame(self)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(20, 20, 20, 20)

        self.page = TablePage(list(encabezados), vacio)
        # la última columna (conjuntos / producciones) se estira; las demás
        # se ajustan al contenido
        header = self.page.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(
            len(encabezados) - 1, QHeaderView.ResizeMode.Stretch
        )
        ws_layout.addWidget(self.page)
        outer.addWidget(workspace)

        self.set_filas(filas)
        self.setStyleSheet(build_results_stylesheet(self.colors, "TableWindow"))

    def set_filas(self, filas: Sequence[Sequence[str]]):
        filas = list(filas)
        self.page.table.setRowCount(len(filas))
        for r, fila in enumerate(filas):
            for c, valor in enumerate(fila):
                self.page.table.setItem(r, c, QTableWidgetItem(str(valor)))
        self.page.set_rows(len(filas))