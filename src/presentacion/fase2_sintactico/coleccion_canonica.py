"""
Ventana (aparte) con la tabla de la colección canónica de items LR(0).

Una fila por estado:
    Estado | Elementos            | Ir_a
    I0     | [E' -> • E $] ...    | Ir_a(I0, E) = I1
                                    Ir_a(I0, T) = I2 ...

Cada fila crece hasta mostrar todos sus elementos completos.

Uso:
    coleccion = ColeccionCanonica(gramatica).construir()
    ColeccionWindow(None, coleccion).show()
"""

from PyQt6.QtWidgets import QHeaderView
from PyQt6.QtCore import Qt

from presentacion.comun import escala
from presentacion.comun.results_window import ResultsWindow, TablePage


class ColeccionWindow(ResultsWindow):
    def __init__(self, parent=None, coleccion=None, colors: dict = None):
        super().__init__(
            parent, title="Pythonizer — Colección canónica", colors=colors,
            size=(760, 520), min_size=(480, 320), footer_text=None,
        )

        self.page = TablePage(
            ["Estado", "Elementos", "Ir_a"], "La colección canónica está vacía.")
        header = self.page.table.horizontalHeader()
        # las columnas se ajustan al texto (sin "…"); si no caben, hay scroll horizontal
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        # el ajuste cuelga de la tabla: colgado del encabezado, Python lo recogía
        tabla = self.page.table
        escala.seguir(
            tabla, lambda: tabla.horizontalHeader().setMinimumSectionSize(escala.px(60)))
        # y cada fila mide lo que sus líneas
        self.page.table.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        self.page.table.setWordWrap(False)
        self.set_pages([("Colección", self.page)])

        self.set_coleccion(coleccion)

    def set_coleccion(self, coleccion):
        estados = list(coleccion.estados) if coleccion is not None else []
        filas = []
        for i, estado in enumerate(estados):
            salidas = [
                f"Ir_a(I{i}, {simbolo}) = I{destino}"
                for (origen, simbolo), destino in coleccion.transiciones.items()
                if origen == i
            ]
            if i in coleccion.estados_aceptacion:
                salidas.append(f"Ir_a(I{i}, $) = aceptación")
            filas.append((f"I{i}", "\n".join(str(e) for e in estado.elementos), "\n".join(salidas)))

        self.page.fill(filas, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.page.table.resizeRowsToContents()
