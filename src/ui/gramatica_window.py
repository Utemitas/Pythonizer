"""
Ventana de resultados del analizador sintáctico (gramáticas .txt).

Muestra los conjuntos Primeros y Siguientes de cada no terminal, una tabla
a la vez, con las mismas pestañas animadas y los mismos colores configurables
que la ventana del lexer (LexerWindow).

Uso:
    GramaticaWindow(None, primeros, siguientes, orden).show()
"""

from typing import Dict, List, Optional, Set

from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QFrame, QPushButton,
    QTableWidgetItem, QHeaderView,
)
from PyQt6.QtCore import Qt, QEvent

from ui.settings import AppSettings, with_defaults
from ui.show_tables import (
    SlidingContainer, TabBar, TablePage, build_results_stylesheet,
)


def _formatear(conjunto: Set[str]) -> str:
    """{ a, b, ε } con ε y $ al final para que se lea mejor."""
    elementos = sorted(conjunto, key=lambda s: (s in ("ε", "$"), s))
    return "{ " + ", ".join(elementos) + " }" if elementos else "{ }"


def _llenar(page: TablePage, orden: List[str], datos: Dict[str, Set[str]]):
    page.table.setRowCount(len(orden))
    for row, no_terminal in enumerate(orden):
        page.table.setItem(row, 0, QTableWidgetItem(no_terminal))
        page.table.setItem(row, 1, QTableWidgetItem(_formatear(datos.get(no_terminal, set()))))
    # la primera columna ocupa solo lo necesario; la de conjuntos se estira
    page.table.horizontalHeader().setSectionResizeMode(
        0, QHeaderView.ResizeMode.ResizeToContents
    )
    page.set_rows(len(orden))


class GramaticaWindow(QDialog):
    def __init__(
        self,
        parent=None,
        primeros: Optional[Dict[str, Set[str]]] = None,
        siguientes: Optional[Dict[str, Set[str]]] = None,
        orden: Optional[List[str]] = None,
        *,
        colors: dict = None,
    ):
        super().__init__(parent)
        primeros = primeros or {}
        siguientes = siguientes or {}
        orden = list(orden) if orden is not None else sorted(primeros)

        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()

        self.setWindowTitle("Pythonizer — Gramática")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.resize(640, 480)
        self.setMinimumSize(480, 360)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---- Barra de pestañas ---------------------------------------------
        tab_wrap = QFrame(self)
        tab_wrap.setObjectName("tabWrap")
        tab_wrap.setFixedHeight(48)
        tab_wrap_layout = QVBoxLayout(tab_wrap)
        tab_wrap_layout.setContentsMargins(20, 10, 20, 0)
        self.tabbar = TabBar(["Primeros", "Siguientes"], tab_wrap)
        self.tabbar.set_on_change(self._go_to_tab)
        tab_wrap_layout.addWidget(self.tabbar)
        outer.addWidget(tab_wrap)

        # ---- Área de trabajo (tablas deslizantes) ---------------------------
        workspace = QFrame(self)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(20, 16, 20, 16)

        self.stack = SlidingContainer(workspace)
        self.page_primeros = TablePage(
            ["No terminal", "Primeros"], "La gramática no tiene no terminales.")
        self.page_siguientes = TablePage(
            ["No terminal", "Siguientes"], "La gramática no tiene no terminales.")
        for page in (self.page_primeros, self.page_siguientes):
            self.stack.add_page(page)
        ws_layout.addWidget(self.stack)
        outer.addWidget(workspace, stretch=1)

        # ---- Pie ------------------------------------------------------------
        footer = QFrame(self)
        footer.setObjectName("footer")
        footer.setFixedHeight(60)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 0, 20, 16)
        footer_layout.addStretch()
        self.btn_close = QPushButton("Cerrar")
        self.btn_close.setObjectName("nextBtn")  # mismo estilo que "Siguiente"
        self.btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_close.setFixedHeight(34)
        self.btn_close.setMinimumWidth(110)
        self.btn_close.clicked.connect(self.accept)
        footer_layout.addWidget(self.btn_close)
        outer.addWidget(footer)

        _llenar(self.page_primeros, orden, primeros)
        _llenar(self.page_siguientes, orden, siguientes)

        self.setStyleSheet(build_results_stylesheet(self.colors, "GramaticaWindow"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        QApplication.instance().installEventFilter(self)

    # ------------------------------------------------------------ navegación
    def _go_to_tab(self, index: int):
        self.stack.go_to(index)

    def _navigate(self, delta: int):
        nxt = self.tabbar._current + delta
        if 0 <= nxt < 2:
            self.tabbar.set_index(nxt)
            self.stack.go_to(nxt)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Left:
            self._navigate(-1)
        elif event.key() == Qt.Key.Key_Right:
            self._navigate(1)
        else:
            super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        # las tablas capturan las flechas; las interceptamos para cambiar de pestaña
        if (
            event.type() == QEvent.Type.KeyPress
            and self.isActiveWindow()
            and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right)
        ):
            self._navigate(-1 if event.key() == Qt.Key.Key_Left else 1)
            return True
        return super().eventFilter(obj, event)

    def done(self, result):
        QApplication.instance().removeEventFilter(self)
        super().done(result)