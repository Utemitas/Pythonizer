"""
UI principal del lexer.

Muestra tres listas (tokens, simbolos, errores) en tablas, una a la vez,
con navegación por pestañas ("Tokens" / "Simbolos" / "Errores") animada
con un deslizamiento horizontal, navegable también con las flechas
izquierda/derecha del teclado. El botón "Siguiente" es independiente de
las pestañas: está pensado para avanzar a la siguiente etapa del pipeline
(p. ej. análisis semántico) y simplemente cierra el diálogo (accept()).

Uso:
    LexerWindow(parent, lexer.reporte()).exec()
"""

import sys
from typing import List

from PyQt6.QtWidgets import (
    QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame, QSizePolicy,
    QButtonGroup, QAbstractItemView, QMessageBox
)
from PyQt6.QtCore import (
    Qt, QEvent, QPoint, QRect, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
)
from PyQt6.QtGui import QMouseEvent

from anaLEX.modelo.token import Token
from anaLEX.modelo.simbolos import Simbolos
from anaLEX.modelo.error_lexico import ErrorLexico
from ui.settings import DEFAULT_COLORS
from ui.color_settings_dialog import ColorSettingsDialog


# --------------------------------------------------------------------------- #
#  Contenedor que desliza entre "páginas" (una tabla a la vez)
# --------------------------------------------------------------------------- #
class SlidingContainer(QWidget):
    """Muestra un widget hijo a la vez, animando el deslizamiento horizontal
    entre uno y otro al cambiar de índice."""

    def __init__(self, parent=None, duration: int = 280):
        super().__init__(parent)
        self._pages: List[QWidget] = []
        self._current = 0
        self._duration = duration
        self._animating = False
        self._anim_group = None

    def add_page(self, widget: QWidget):
        widget.setParent(self)
        if not self._pages:
            widget.setGeometry(0, 0, self.width(), self.height())
            widget.show()
        else:
            widget.hide()
        self._pages.append(widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._pages and not self._animating:
            self._pages[self._current].setGeometry(0, 0, self.width(), self.height())

    def current_index(self) -> int:
        return self._current

    def go_to(self, index: int):
        if self._animating or index == self._current:
            return
        if not (0 <= index < len(self._pages)):
            return

        going_forward = index > self._current
        current_widget = self._pages[self._current]
        next_widget = self._pages[index]

        w, h = self.width(), self.height()
        start_x = w if going_forward else -w

        next_widget.setGeometry(start_x, 0, w, h)
        next_widget.show()
        next_widget.raise_()

        anim_current = QPropertyAnimation(current_widget, b"pos", self)
        anim_current.setDuration(self._duration)
        anim_current.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim_current.setStartValue(QPoint(0, 0))
        anim_current.setEndValue(QPoint(-start_x, 0))

        anim_next = QPropertyAnimation(next_widget, b"pos", self)
        anim_next.setDuration(self._duration)
        anim_next.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim_next.setStartValue(QPoint(start_x, 0))
        anim_next.setEndValue(QPoint(0, 0))

        group = QParallelAnimationGroup(self)
        group.addAnimation(anim_current)
        group.addAnimation(anim_next)
        self._animating = True

        def _on_finished():
            current_widget.hide()
            current_widget.move(0, 0)
            self._current = index
            self._animating = False

        group.finished.connect(_on_finished)
        self._anim_group = group  # evita que el GC lo recoja a mitad de animación
        group.start()


# --------------------------------------------------------------------------- #
#  Pestaña con indicador subrayado
# --------------------------------------------------------------------------- #
class TabBar(QWidget):
    """Barra de pestañas tipo 'Tokens | Simbolos | Errores' con un
    subrayado que se anima hacia el botón activo."""

    def __init__(self, labels: List[str], parent=None):
        super().__init__(parent)
        self._buttons: List[QPushButton] = []
        self._current = 0
        self._on_change = None  # callback(index)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(28)
        layout.addStretch()

        group = QButtonGroup(self)
        group.setExclusive(True)
        for i, text in enumerate(labels):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setObjectName("tabButton")
            btn.clicked.connect(lambda _, idx=i: self._select(idx))
            group.addButton(btn)
            layout.addWidget(btn)
            self._buttons.append(btn)
        layout.addStretch()

        self._underline = QFrame(self)
        self._underline.setObjectName("tabUnderline")
        self._underline.setFixedHeight(3)

        self._buttons[0].setChecked(True)

    def showEvent(self, event):
        super().showEvent(event)
        self._move_underline(animated=False)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._move_underline(animated=False)

    def set_on_change(self, callback):
        self._on_change = callback

    def _select(self, index: int):
        if index == self._current:
            return
        self._current = index
        self._move_underline(animated=True)
        if self._on_change:
            self._on_change(index)

    def set_index(self, index: int):
        """Sincroniza la pestaña activa sin disparar el callback (usado por 'Siguiente')."""
        if 0 <= index < len(self._buttons):
            self._current = index
            self._buttons[index].setChecked(True)
            self._move_underline(animated=True)

    def _move_underline(self, animated: bool):
        btn = self._buttons[self._current]
        target = QRect(btn.x(), self.height() - 3, btn.width(), 3)
        if not animated:
            self._underline.setGeometry(target)
            return
        anim = QPropertyAnimation(self._underline, b"geometry", self)
        anim.setDuration(220)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.setStartValue(self._underline.geometry())
        anim.setEndValue(target)
        anim.start()
        self._underline_anim = anim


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
#  Tablas
# --------------------------------------------------------------------------- #
def _make_table(headers: List[str]) -> QTableWidget:
    table = QTableWidget()
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.verticalHeader().setVisible(False)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.setAlternatingRowColors(True)
    table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return table


class TablePage(QWidget):
    """Envuelve una tabla y, cuando no hay filas, muestra un mensaje
    centrado en su lugar en vez de dejar la tabla en blanco."""

    def __init__(self, headers: List[str], empty_text: str, parent=None):
        super().__init__(parent)
        self.table = _make_table(headers)

        self.empty_label = QLabel(empty_text, self)
        self.empty_label.setObjectName("emptyState")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.empty_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.empty_label, 1)
        self.empty_label.hide()

    def set_rows(self, count: int):
        vacio = count == 0
        self.table.setVisible(not vacio)
        self.empty_label.setVisible(vacio)


def _fill_tokens(page: TablePage, tokens: List[Token]):
    page.table.setRowCount(len(tokens))
    for row, tok in enumerate(tokens):
        page.table.setItem(row, 0, QTableWidgetItem(tok.tipo))
        page.table.setItem(row, 1, QTableWidgetItem(tok.lexema))
        page.table.setItem(row, 2, QTableWidgetItem(str(tok.linea)))
        page.table.setItem(row, 3, QTableWidgetItem(str(tok.columna)))
    page.set_rows(len(tokens))


def _fill_simbolos(page: TablePage, simbolos: List[Simbolos]):
    page.table.setRowCount(len(simbolos))
    for row, s in enumerate(simbolos):
        page.table.setItem(row, 0, QTableWidgetItem(s.nombre))
        page.table.setItem(row, 1, QTableWidgetItem(str(s.primera_linea)))
        page.table.setItem(row, 2, QTableWidgetItem(str(s.contador)))
    page.set_rows(len(simbolos))


def _fill_errores(page: TablePage, errores: List[ErrorLexico]):
    page.table.setRowCount(len(errores))
    for row, e in enumerate(errores):
        page.table.setItem(row, 0, QTableWidgetItem(e.mensaje))
        page.table.setItem(row, 1, QTableWidgetItem(e.lexema))
        page.table.setItem(row, 2, QTableWidgetItem(str(e.linea)))
        page.table.setItem(row, 3, QTableWidgetItem(str(e.columna)))
    page.set_rows(len(errores))


# --------------------------------------------------------------------------- #
#  Ventana principal
# --------------------------------------------------------------------------- #
class LexerWindow(QDialog):
    """
    Se usa como un diálogo modal:

        LexerWindow(self, lexer.reporte()).exec()

    ``reporte`` puede ser un dict, una tupla/lista de 3 listas
    (tokens, simbolos, errores) o un objeto con esos atributos.
    También se puede construir pasando las listas directamente:

        LexerWindow(self, tokens=tokens, simbolos=simbolos, errores=errores)

    Cualquiera de las listas puede venir vacía sin problema: esa pestaña
    simplemente muestra un mensaje en lugar de una tabla en blanco.

    Navegación entre pestañas: clic en "Tokens/Simbolos/Errores" o con las
    flechas ←/→ del teclado.

    El botón "Siguiente" NO tiene relación con las pestañas: cierra el
    diálogo (accept()) para que el código que lo invocó continúe con el
    siguiente paso del pipeline (p. ej. lanzar el análisis semántico).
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
        super().__init__(parent)

        if tokens is None and simbolos is None and errores is None:
            tokens, simbolos, errores = _parse_reporte(reporte)
        else:
            tokens = list(tokens or [])
            simbolos = list(simbolos or [])
            errores = list(errores or [])

        self.colors = dict(colors or DEFAULT_COLORS)

        # Ventana sin marco, con esquinas redondeadas propias (como en el boceto)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(640, 480)
        self.setMinimumSize(480, 360)

        self._drag_pos = None
        self._maximized_normal_geom = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame(self)
        self.card.setObjectName("card")
        outer.addWidget(self.card)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)

        # ---- Barra de título ---------------------------------------------
        self.titlebar = QFrame(self.card)
        self.titlebar.setObjectName("titlebar")
        self.titlebar.setFixedHeight(40)
        tb_layout = QHBoxLayout(self.titlebar)
        tb_layout.setContentsMargins(14, 0, 10, 0)

        title = QLabel("lexer")
        title.setObjectName("titleLabel")
        tb_layout.addWidget(title)
        tb_layout.addStretch()

        self.btn_colors = QPushButton("\u25CF")  # icono simple, personalizar colores
        self.btn_colors.setObjectName("winBtn")
        self.btn_colors.setFixedSize(28, 28)
        self.btn_colors.setToolTip("Personalizar colores")
        self.btn_colors.clicked.connect(self._open_color_dialog)
        tb_layout.addWidget(self.btn_colors)

        self.btn_min = QPushButton("\u2500")
        self.btn_max = QPushButton("\u25A1")
        self.btn_close = QPushButton("\u2715")
        for b, cb, oname in (
            (self.btn_min, self.showMinimized, "winBtn"),
            (self.btn_max, self._toggle_max, "winBtn"),
            (self.btn_close, self.reject, "winBtnClose"),
        ):
            b.setObjectName(oname)
            b.setFixedSize(28, 28)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(cb)
            tb_layout.addWidget(b)

        card_layout.addWidget(self.titlebar)

        # ---- Barra de pestañas ---------------------------------------------
        tab_wrap = QFrame(self.card)
        tab_wrap.setObjectName("tabWrap")
        tab_wrap.setFixedHeight(48)
        tab_wrap_layout = QVBoxLayout(tab_wrap)
        tab_wrap_layout.setContentsMargins(20, 10, 20, 0)
        self.tabbar = TabBar(["Tokens", "Simbolos", "Errores"], tab_wrap)
        self.tabbar.set_on_change(self._go_to_tab)
        tab_wrap_layout.addWidget(self.tabbar)
        card_layout.addWidget(tab_wrap)

        # ---- Área de trabajo (tablas deslizantes) ---------------------------
        workspace = QFrame(self.card)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        ws_layout.setContentsMargins(20, 16, 20, 16)

        self.stack = SlidingContainer(workspace)
        self.page_tokens = TablePage(
            ["Token", "Lexema", "Línea", "Columna"], "No se generaron tokens.")
        self.page_simbolos = TablePage(
            ["Nombre", "Primera línea", "No. apariciones"], "No hay símbolos en la tabla.")
        self.page_errores = TablePage(
            ["Mensaje", "Lexema", "Línea", "Columna"], "No se encontraron errores léxicos.")
        for page in (self.page_tokens, self.page_simbolos, self.page_errores):
            self.stack.add_page(page)
        ws_layout.addWidget(self.stack)
        card_layout.addWidget(workspace, stretch=1)

        # ---- Pie: botón Siguiente -------------------------------------------
        footer = QFrame(self.card)
        footer.setObjectName("footer")
        footer.setFixedHeight(60)
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 0, 20, 16)
        footer_layout.addStretch()
        self.btn_next = QPushButton("Siguiente")
        self.btn_next.setObjectName("nextBtn")
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.setFixedHeight(34)
        self.btn_next.setMinimumWidth(110)
        self.btn_next.clicked.connect(self._on_next_clicked)
        footer_layout.addWidget(self.btn_next)
        card_layout.addWidget(footer)

        self.set_data(tokens, simbolos, errores)
        self._apply_colors()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        QApplication.instance().installEventFilter(self)

    # ---------------------------------------------------------------- datos
    def set_data(self, tokens: List[Token], simbolos: List[Simbolos], errores: List[ErrorLexico]):
        _fill_tokens(self.page_tokens, tokens or [])
        _fill_simbolos(self.page_simbolos, simbolos or [])
        _fill_errores(self.page_errores, errores or [])

    # ------------------------------------------------------------ navegación
    def _go_to_tab(self, index: int):
        self.stack.go_to(index)

    def _navigate(self, delta: int):
        """Mueve la pestaña activa con las flechas del teclado (←/→)."""
        nxt = self.tabbar._current + delta
        if 0 <= nxt < 3:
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
        # Las tablas capturan las flechas para moverse entre celdas; las
        # interceptamos aquí primero para que sigan cambiando de pestaña.
        if event.type() == QEvent.Type.KeyPress and event.key() in (
            Qt.Key.Key_Left, Qt.Key.Key_Right,
        ):
            self._navigate(-1 if event.key() == Qt.Key.Key_Left else 1)
            return True
        return super().eventFilter(obj, event)

    def _on_next_clicked(self):
        QMessageBox.information(self, "Siguiente", "Aquí se avanzaría a la siguiente etapa del pipeline (p. ej. análisis semántico).")
        # No tiene relación con las pestañas: cierra el diálogo indicando
        # que el usuario quiere avanzar (p. ej. a análisis semántico).
        self.accept()

    def done(self, result):
        QApplication.instance().removeEventFilter(self)
        super().done(result)

    # -------------------------------------------------------------- colores
    def _open_color_dialog(self):
        dialog = ColorSettingsDialog(self.colors, self)
        dialog.colorsPreview.connect(self._on_colors_preview)
        if dialog.exec():
            self.colors = dialog.result_colors()
            self._apply_colors()

    def _on_colors_preview(self, colors: dict):
        self.colors = dict(colors)
        self._apply_colors()

    def _apply_colors(self):
        c = self.colors
        self.setStyleSheet(f"""
            #card {{
                background-color: {c['workspace_bg']};
                border-radius: 14px;
            }}
            #titlebar {{
                background-color: {c['titlebar_bg']};
                border-top-left-radius: 14px;
                border-top-right-radius: 14px;
            }}
            #titleLabel {{
                color: {c['text_color']};
                font-size: 14px;
                font-weight: 600;
            }}
            #tabWrap {{
                background-color: {c['sidebar_bg']};
            }}
            #workspace {{
                background-color: {c['workspace_bg']};
            }}
            #footer {{
                background-color: {c['workspace_bg']};
                border-bottom-left-radius: 14px;
                border-bottom-right-radius: 14px;
            }}
            QPushButton#tabButton {{
                background: transparent;
                border: none;
                color: {c['text_color']};
                font-size: 13px;
                padding: 4px 2px;
            }}
            QPushButton#tabButton:checked {{
                color: {c['text_color']};
                font-weight: 600;
            }}
            #tabUnderline {{
                background-color: {c['text_color']};
                border-radius: 1px;
            }}
            QPushButton#winBtn, QPushButton#winBtnClose {{
                background-color: {c['button_bg']};
                color: {c['text_color']};
                border: none;
                border-radius: 6px;
            }}
            QPushButton#winBtn:hover {{
                background-color: rgba(255,255,255,0.12);
            }}
            QPushButton#winBtnClose:hover {{
                background-color: #e04b4b;
            }}
            QPushButton#nextBtn {{
                background-color: {c['button_bg']};
                color: {c['text_color']};
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 8px;
                padding: 0 18px;
            }}
            QPushButton#nextBtn:hover {{
                background-color: rgba(255,255,255,0.10);
            }}
            QTableWidget {{
                background-color: {c['workspace_bg']};
                color: {c['text_color']};
                gridline-color: rgba(255,255,255,0.08);
                border: 1px solid rgba(255,255,255,0.08);
                border-radius: 6px;
            }}
            QHeaderView::section {{
                background-color: {c['sidebar_bg']};
                color: {c['text_color']};
                border: none;
                padding: 6px;
            }}
            QLabel#emptyState {{
                color: rgba({int(c['text_color'][1:3], 16)}, {int(c['text_color'][3:5], 16)}, {int(c['text_color'][5:7], 16)}, 0.55);
                font-size: 13px;
                font-style: italic;
            }}
        """)

    # ------------------------------------------------------- mover/maximizar
    def _toggle_max(self):
        if self._maximized_normal_geom is None:
            self._maximized_normal_geom = self.geometry()
            self.setGeometry(self.screen().availableGeometry())
        else:
            self.setGeometry(self._maximized_normal_geom)
            self._maximized_normal_geom = None

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton and self.titlebar.geometry().contains(event.position().toPoint()):
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        self._drag_pos = None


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