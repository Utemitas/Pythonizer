"""
Ventana (aparte) con la traza del análisis sintáctico LR (AnaSinLR) de un
programa .java con una gramática .txt.

Arriba, el resultado (cadena aceptada o el error sintáctico) y, abajo, una
fila por paso del analizador:
    Paso | Pila          | Entrada         | Acción
    1    | 0             | id * id $       | d5
    2    | 0 id 5        | * id $          | r6: F -> id

Uso:
    analizador = AnaSinLR(tokens, gramatica)
    AnalisisSintacticoWindow(None, analizador, aceptada, mensaje, "P1.java").show()
"""

from PyQt6.QtWidgets import QHeaderView

from ui.results_window import ResultsWindow, TablePage


def _simbolos(lista) -> str:
    return " ".join(str(s) for s in lista)


class AnalisisSintacticoWindow(ResultsWindow):
    def __init__(self, parent=None, analizador=None, aceptada: bool = False,
                 mensaje: str = "", programa: str = "", *, colors: dict = None):
        titulo = "Pythonizer — Análisis sintáctico"
        super().__init__(
            parent, title=f"{titulo} — {programa}" if programa else titulo,
            colors=colors, size=(860, 560), min_size=(520, 360),
        )

        self.banner = self.make_banner(self._texto_resultado(aceptada, mensaje, programa), aceptada)

        self.page = TablePage(
            ["Paso", "Pila", "Entrada", "Acción"], "El analizador no registró pasos.")
        t = self.page.table
        t.setWordWrap(False)
        header = t.horizontalHeader()
        for col in range(3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        self.set_pages([("Traza", self.page)], header=self.banner)
        self.set_traza(analizador, aceptada)

    @staticmethod
    def _texto_resultado(aceptada: bool, mensaje: str, programa: str) -> str:
        if aceptada:
            de = f" {programa}" if programa else ""
            return f"✓  El programa{de} es sintácticamente correcto (cadena aceptada)."
        return f"✗  {programa}: {mensaje}" if programa else f"✗  {mensaje}"

    def set_traza(self, analizador, aceptada: bool):
        pasos = list(zip(analizador.hist_pila, analizador.hist_entrada, analizador.hist_salida)) \
            if analizador is not None else []
        self.page.fill(
            (i, _simbolos(pila), _simbolos(entrada), salida)
            for i, (pila, entrada, salida) in enumerate(pasos, start=1)
        )

        # el último paso es el que decide (aceptar o error): en negritas
        if pasos:
            self.page.bold_row(len(pasos) - 1)
            if not aceptada:
                self.page.table.scrollToBottom()
