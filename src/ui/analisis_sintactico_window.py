"""
Ventana (aparte) con la traza del análisis sintáctico LR (AnaSinLR) de un
programa .java con una gramática .txt.

Arriba, el resultado (cadena aceptada o el error sintáctico) y, abajo, una
fila por paso del analizador:
    Paso | Pila          | Entrada         | Acción
    1    | 0             | id * id $       | d5
    2    | 0 id 5        | * id $          | r6: F -> id

Usa el mismo estilo que las demás ventanas de resultados.

Uso:
    analizador = AnaSinLR(tokens, gramatica)
    AnalisisSintacticoWindow(None, analizador, aceptada, mensaje, "P1.java").show()
"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFrame, QLabel, QPushButton,
    QTableWidgetItem, QHeaderView,
)
from PyQt6.QtCore import Qt

from ui.settings import AppSettings, with_defaults, is_dark
from ui.show_tables import TablePage, build_results_stylesheet

OK_COLOR = "#388a34"
ERROR_COLOR = "#e51400"


def _simbolos(lista) -> str:
    return " ".join(str(s) for s in lista)


class AnalisisSintacticoWindow(QDialog):
    def __init__(self, parent=None, analizador=None, aceptada: bool = False,
                 mensaje: str = "", programa: str = "", *, colors: dict = None):
        super().__init__(parent)
        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()

        titulo = "Pythonizer — Análisis sintáctico"
        self.setWindowTitle(f"{titulo} — {programa}" if programa else titulo)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.resize(860, 560)
        self.setMinimumSize(520, 360)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        workspace = QFrame(self)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(20, 20, 20, 16)
        ws_layout.setSpacing(12)

        # ---- Resultado -------------------------------------------------------
        self.banner = QLabel(self._texto_resultado(aceptada, mensaje, programa), workspace)
        self.banner.setObjectName("resultBanner")
        self.banner.setProperty("ok", aceptada)
        self.banner.setWordWrap(True)
        self.banner.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        ws_layout.addWidget(self.banner)

        # ---- Traza -----------------------------------------------------------
        self.page = TablePage(
            ["Paso", "Pila", "Entrada", "Acción"], "El analizador no registró pasos.")
        t = self.page.table
        t.setWordWrap(False)
        header = t.horizontalHeader()
        for col in range(3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        ws_layout.addWidget(self.page)
        outer.addWidget(workspace, stretch=1)

        # ---- Pie: botón Cerrar ----------------------------------------------
        footer = QFrame(self)
        footer.setObjectName("footer")
        footer.setFixedHeight(60)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 0, 20, 16)
        footer_layout.addStretch()
        self.btn_close = QPushButton("Cerrar")
        self.btn_close.setObjectName("nextBtn")
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setFixedHeight(34)
        self.btn_close.setMinimumWidth(110)
        self.btn_close.clicked.connect(self.accept)
        footer_layout.addWidget(self.btn_close)
        outer.addWidget(footer)

        self.setStyleSheet(
            build_results_stylesheet(self.colors, "AnalisisSintacticoWindow")
            + self._banner_qss()
        )
        self.set_traza(analizador, aceptada)

    @staticmethod
    def _texto_resultado(aceptada: bool, mensaje: str, programa: str) -> str:
        if aceptada:
            de = f" {programa}" if programa else ""
            return f"✓  El programa{de} es sintácticamente correcto (cadena aceptada)."
        return f"✗  {programa}: {mensaje}" if programa else f"✗  {mensaje}"

    def _banner_qss(self) -> str:
        dark = is_dark(self.colors["workspace_bg"])
        ok_bg = "#1f3320" if dark else "#eef6ee"
        err_bg = "#3a1d1b" if dark else "#fdeeed"
        return f"""
            QLabel#resultBanner {{
                color: {self.colors['text_color']};
                font-size: 13px;
                padding: 8px 12px;
                border-left: 3px solid {ERROR_COLOR};
                background-color: {err_bg};
            }}
            QLabel#resultBanner[ok="true"] {{
                border-left: 3px solid {OK_COLOR};
                background-color: {ok_bg};
            }}
        """

    def set_traza(self, analizador, aceptada: bool):
        pasos = list(zip(analizador.hist_pila, analizador.hist_entrada, analizador.hist_salida)) \
            if analizador is not None else []
        t = self.page.table
        t.setRowCount(len(pasos))
        for fila, (pila, entrada, salida) in enumerate(pasos):
            textos = (str(fila + 1), _simbolos(pila), _simbolos(entrada), str(salida))
            for col, texto in enumerate(textos):
                t.setItem(fila, col, QTableWidgetItem(texto))

        # el último paso es el que decide (aceptar o error): en negritas
        if pasos:
            for col in range(4):
                item = t.item(len(pasos) - 1, col)
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            if not aceptada:
                t.scrollToBottom()
        self.page.set_rows(len(pasos))
