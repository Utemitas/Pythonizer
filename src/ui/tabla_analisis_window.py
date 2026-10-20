"""
Ventana de resultados de la tabla de análisis sintáctico SLR(1) (gramáticas .txt).

Pestañas animadas, con el mismo estilo y navegación que LexerWindow:
    Acciones   : Estado | terminales (y '$')  -> dj / rk / aceptar / error
    Ir_a       : Estado | no terminales       -> j
    Conflictos : solo si la gramática NO es SLR(1); una fila por cada
                 celda en conflicto (Estado | Símbolo | Acciones en pugna)

En la pestaña Acciones, las celdas en conflicto listan todas sus acciones
separadas por coma, p. ej. "d3, r1".

Uso:
    TablaAnalisisWindow(None, tabla).show()
"""

from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QFrame, QPushButton,
    QTableWidgetItem,
)
from PyQt6.QtCore import Qt, QEvent

from ui.settings import AppSettings, with_defaults
from ui.show_tables import (
    SlidingContainer, TabBar, TablePage, build_results_stylesheet,
)
from anaSIN.Tabla_Analisis.tabla_analisis import ERROR


def _texto_accion(tabla, estado, terminal) -> str:
    """Celda de ACTION: los conflictos se muestran todos, separados por coma."""
    celda = (estado, terminal)
    if celda in tabla.conflictos:
        return ", ".join(tabla.conflictos[celda])
    return tabla.acciones.get(celda, "")


def _llenar_acciones(page: TablePage, tabla):
    terminales = tabla.columnas_terminales
    n_estados = len(tabla.coleccion.estados)
    page.table.setRowCount(n_estados)
    for estado in range(n_estados):
        celda_estado = QTableWidgetItem(str(estado))
        celda_estado.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        page.table.setItem(estado, 0, celda_estado)
        for col, terminal in enumerate(terminales, start=1):
            item = QTableWidgetItem(_texto_accion(tabla, estado, terminal))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            page.table.setItem(estado, col, item)
    page.set_rows(n_estados)


def _llenar_ir_a(page: TablePage, tabla):
    no_terminales = tabla.columnas_no_terminales
    n_estados = len(tabla.coleccion.estados)
    page.table.setRowCount(n_estados)
    for estado in range(n_estados):
        celda_estado = QTableWidgetItem(str(estado))
        celda_estado.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        page.table.setItem(estado, 0, celda_estado)
        for col, no_terminal in enumerate(no_terminales, start=1):
            valor = tabla.ir_a.get((estado, no_terminal), ERROR)
            texto = "" if valor == ERROR else str(valor)
            item = QTableWidgetItem(texto)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            page.table.setItem(estado, col, item)
    page.set_rows(n_estados)


def _llenar_conflictos(page: TablePage, tabla):
    filas = sorted(tabla.conflictos.items())  # ((estado, terminal), acciones)
    page.table.setRowCount(len(filas))
    for fila, ((estado, terminal), acciones) in enumerate(filas):
        valores = [str(estado), terminal, ", ".join(acciones)]
        for col, valor in enumerate(valores):
            item = QTableWidgetItem(valor)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            page.table.setItem(fila, col, item)
    page.set_rows(len(filas))


class TablaAnalisisWindow(QDialog):
    def __init__(self, parent=None, tabla=None, *, colors: dict = None):
        super().__init__(parent)
        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()

        self.setWindowTitle("Pythonizer — Tabla de análisis")
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        self.resize(760, 520)
        self.setMinimumSize(480, 360)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Las pestañas dependen de si hay conflictos: "Conflictos" solo existe
        # cuando la gramática no es SLR(1).
        tab_names = ["Acciones", "Ir_a"]
        hay_conflictos = bool(tabla and tabla.conflictos)
        if hay_conflictos:
            tab_names.append("Conflictos")
        self._n_pestanas = len(tab_names)

        # ---- Barra de pestañas ---------------------------------------------
        tab_wrap = QFrame(self)
        tab_wrap.setObjectName("tabWrap")
        tab_wrap.setFixedHeight(48)
        tab_wrap_layout = QVBoxLayout(tab_wrap)
        tab_wrap_layout.setContentsMargins(20, 10, 20, 0)
        self.tabbar = TabBar(tab_names, tab_wrap)
        self.tabbar.set_on_change(self._go_to_tab)
        tab_wrap_layout.addWidget(self.tabbar)
        outer.addWidget(tab_wrap)

        # ---- Área de trabajo (tablas deslizantes) ---------------------------
        workspace = QFrame(self)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(20, 16, 20, 16)

        terminales = tabla.columnas_terminales if tabla else []
        no_terminales = tabla.columnas_no_terminales if tabla else []
        vacio = "La tabla de análisis está vacía."

        self.stack = SlidingContainer(workspace)
        self.page_acciones = TablePage(["Estado"] + terminales, vacio)
        self.page_ir_a = TablePage(["Estado"] + no_terminales, vacio)
        paginas = [self.page_acciones, self.page_ir_a]
        if hay_conflictos:
            self.page_conflictos = TablePage(
                ["Estado", "Símbolo", "Acciones en conflicto"], "No hay conflictos.")
            paginas.append(self.page_conflictos)
        for page in paginas:
            self.stack.add_page(page)
        ws_layout.addWidget(self.stack)
        outer.addWidget(workspace, stretch=1)

        # ---- Pie: botón Cerrar ----------------------------------------------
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

        self.set_tabla(tabla)

        self.setStyleSheet(build_results_stylesheet(self.colors, "TablaAnalisisWindow"))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        QApplication.instance().installEventFilter(self)

    # ---------------------------------------------------------------- datos
    def set_tabla(self, tabla):
        if tabla is None:
            return
        _llenar_acciones(self.page_acciones, tabla)
        _llenar_ir_a(self.page_ir_a, tabla)
        if tabla.conflictos:
            _llenar_conflictos(self.page_conflictos, tabla)

    # ------------------------------------------------------------ navegación
    def _go_to_tab(self, index: int):
        self.stack.go_to(index)

    def _navigate(self, delta: int):
        nxt = self.tabbar._current + delta
        if 0 <= nxt < self._n_pestanas:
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
