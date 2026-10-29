"""
Ventana (aparte) con la tabla de la colección canónica de items LR(0).

Una fila por estado:
    Estado | Elementos            | Ir_a
    I0     | [E' -> • E $] ...    | Ir_a(I0, E) = I1
                                    Ir_a(I0, T) = I2 ...

Cada fila crece hasta mostrar todos sus elementos completos.

Usa el mismo estilo que las ventanas del lexer y de Primeros/Siguientes.

Uso:
    coleccion = ColeccionCanonica(gramatica).construir()
    ColeccionWindow(None, coleccion).show()
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFrame, QTableWidgetItem, QHeaderView,
)
from PyQt6.QtCore import Qt

from ui.settings import AppSettings, with_defaults
from ui.show_tables import TablePage, build_results_stylesheet


class ColeccionWindow(QDialog):
    def __init__(self, parent=None, coleccion=None, colors: dict = None):
        super().__init__(parent)
        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()

        self.setWindowTitle("Pythonizer — Colección canónica")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.resize(760, 520)
        self.setMinimumSize(480, 320)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        workspace = QFrame(self)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(20, 20, 20, 20)

        self.page = TablePage(
            ["Estado", "Elementos", "Ir_a"], "La colección canónica está vacía.")
        header = self.page.table.horizontalHeader()
        # las columnas se ajustan al texto (sin "…"); si no caben, hay scroll horizontal
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setMinimumSectionSize(60)
        # y cada fila mide lo que sus líneas (también después de aplicar el estilo)
        self.page.table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        self.page.table.setWordWrap(False)
        ws_layout.addWidget(self.page)
        outer.addWidget(workspace)

        self.set_coleccion(coleccion)
        self.setStyleSheet(build_results_stylesheet(self.colors, "ColeccionWindow"))

    def set_coleccion(self, coleccion):
        estados = list(coleccion.estados) if coleccion is not None else []
        t = self.page.table
        t.setRowCount(len(estados))

        for i, estado in enumerate(estados):
            elementos = "\n".join(str(e) for e in estado.elementos)

            salidas = [
                f"Ir_a(I{i}, {simbolo}) = I{destino}"
                for (origen, simbolo), destino in coleccion.transiciones.items()
                if origen == i
            ]
            if i in coleccion.estados_aceptacion:
                salidas.append(f"Ir_a(I{i}, $) = aceptación")

            for col, texto in enumerate((f"I{i}", elementos, "\n".join(salidas))):
                item = QTableWidgetItem(texto)
                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
                t.setItem(i, col, item)

        t.resizeRowsToContents()
        self.page.set_rows(len(estados))