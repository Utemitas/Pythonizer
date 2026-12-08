"""
Base común de todas las ventanas de resultados.

``ResultsWindow`` es la clase padre: pone la ventana del sistema, los colores,
las pestañas animadas (←/→ también las cambian) y el pie con su botón. Las hijas
solo crean sus ``TablePage``, las pasan a ``set_pages`` y les dan sus datos:

    class MiVentana(ResultsWindow):
        def __init__(self, parent=None, filas=()):
            super().__init__(parent, title="Pythonizer — Mi ventana")
            self.page_a = TablePage(["A", "B"], "No hay datos.")
            self.page_c = TablePage(["C"], "No hay datos.")
            self.set_pages([("Primera", self.page_a), ("Segunda", self.page_c)])
            self.page_a.fill(filas)

Con una sola página no se muestra la barra de pestañas.
"""

from typing import Iterable, List, Optional, Sequence, Tuple

from PyQt6.QtWidgets import (
    QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame, QSizePolicy,
    QButtonGroup, QAbstractItemView, QTreeView,
)
from PyQt6.QtCore import (
    Qt, QEvent, QPoint, QRect, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup,
)

from presentacion.comun import escala
from presentacion.comun.settings import (
    AppSettings, with_defaults, rgba, tint, border_for, controls_qss, scrollbar_qss,
    ACCENT, MUTED_TEXT, is_dark,
)

_UNDERLINE_H = 1  # como el borde de la pestaña activa en los paneles de VS Code
_ALTO_FILA = 30   # de las tablas, al 100 %

OK_COLOR = "#388a34"
ERROR_COLOR = "#e51400"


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
        layout.setSpacing(escala.px(28))
        layout.addStretch()

        group = QButtonGroup(self)
        group.setExclusive(True)
        for i, text in enumerate(labels):
            btn = QPushButton(text.upper())  # títulos de panel de VS Code: en mayúsculas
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

        self._buttons[0].setChecked(True)

    def showEvent(self, event):
        super().showEvent(event)
        self._move_underline(animated=False)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.aplicar_escala()

    def aplicar_escala(self):
        # con mucho zoom las pestañas se juntan antes que recortarse
        libre = self.width() - sum(b.sizeHint().width() for b in self._buttons)
        hueco = libre // (len(self._buttons) + 1)
        self.layout().setSpacing(max(escala.px(4), min(escala.px(28), hueco)))
        self.layout().activate()
        self._move_underline(animated=False)

    def set_on_change(self, callback):
        self._on_change = callback

    def current(self) -> int:
        return self._current

    def _select(self, index: int):
        if index == self._current:
            return
        self._current = index
        self._move_underline(animated=True)
        if self._on_change:
            self._on_change(index)

    def set_index(self, index: int):
        """Sincroniza la pestaña activa sin disparar el callback."""
        if 0 <= index < len(self._buttons):
            self._current = index
            self._buttons[index].setChecked(True)
            self._move_underline(animated=True)

    def _move_underline(self, animated: bool):
        btn = self._buttons[self._current]
        alto = escala.px(_UNDERLINE_H)
        self._underline.setFixedHeight(alto)
        target = QRect(btn.x(), self.height() - alto, btn.width(), alto)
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
    # el alto de fila no sigue solo al zoom
    escala.seguir(table, lambda: table.verticalHeader().setDefaultSectionSize(escala.px(_ALTO_FILA)))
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

    def fill(self, rows: Iterable[Sequence], align: Optional[Qt.AlignmentFlag] = None):
        """Llena la tabla con una secuencia de valores por fila."""
        rows = list(rows)
        self.table.setRowCount(len(rows))
        for r, fila in enumerate(rows):
            for c, valor in enumerate(fila):
                item = QTableWidgetItem(str(valor))
                if align is not None:
                    item.setTextAlignment(align)
                self.table.setItem(r, c, item)
        self.set_rows(len(rows))

    def bold_row(self, row: int):
        for col in range(self.table.columnCount()):
            item = self.table.item(row, col)
            if item is not None:
                font = item.font()
                font.setBold(True)
                item.setFont(font)


def _en_pantalla(ventana: QWidget, medida: Tuple[int, int]) -> Tuple[int, int]:
    """``medida`` al zoom actual, sin pasarse del tamaño de la pantalla."""
    ancho, alto = escala.px(medida[0]), escala.px(medida[1])
    pantalla = ventana.screen() or QApplication.primaryScreen()
    if pantalla is not None:
        libre = pantalla.availableGeometry()
        ancho, alto = min(ancho, libre.width()), min(alto, libre.height())
    return ancho, alto


# --------------------------------------------------------------------------- #
#  Clase padre de las ventanas
# --------------------------------------------------------------------------- #
class ResultsWindow(QDialog):
    def __init__(
        self,
        parent=None,
        *,
        title: str = "Pythonizer",
        colors: dict = None,
        size: Tuple[int, int] = (640, 480),
        min_size: Tuple[int, int] = (480, 360),
        footer_text: Optional[str] = "Cerrar",
    ):
        super().__init__(parent)
        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()
        self._footer_text = footer_text
        self.tabbar: Optional[TabBar] = None
        self.stack: Optional[SlidingContainer] = None
        self._n_pages = 0

        # Ventana normal del sistema: marco, barra de título, doble clic en la
        # barra para maximizar, botones de minimizar/maximizar/cerrar y
        # redimensionable por los bordes.
        self.setWindowTitle(title)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.WindowMinMaxButtonsHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setSizeGripEnabled(True)
        escala.seguir(self, lambda: self.setMinimumSize(*_en_pantalla(self, min_size)))
        self.resize(*_en_pantalla(self, size))
        escala.avisos.cambiada.connect(self._escalar_columnas)

    def _escalar_columnas(self, razon: float):
        """Las columnas de ancho fijo crecen con el zoom."""
        for vista in self.findChildren(QAbstractItemView):
            if isinstance(vista, QTableWidget):
                encabezado = vista.horizontalHeader()
            elif isinstance(vista, QTreeView):
                encabezado = vista.header()
            else:
                continue
            for i in range(encabezado.count()):
                if encabezado.sectionResizeMode(i) == QHeaderView.ResizeMode.Interactive:
                    encabezado.resizeSection(i, round(encabezado.sectionSize(i) * razon))

    # ------------------------------------------------------------ construcción
    def set_pages(self, pages: List[Tuple[str, QWidget]], *, header: QWidget = None):
        """Arma la ventana. ``pages`` es [(título de la pestaña, widget), ...]
        y ``header`` un widget opcional encima de las tablas."""
        self._n_pages = len(pages)
        con_pestanas = self._n_pages > 1
        con_pie = self._footer_text is not None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        if con_pestanas:
            outer.addWidget(self._build_tab_wrap([titulo for titulo, _ in pages]))

        workspace = QFrame(self)
        workspace.setObjectName("workspace")
        ws_layout = QVBoxLayout(workspace)
        def medidas():
            ws_layout.setContentsMargins(
                escala.px(20), escala.px(16 if con_pestanas else 20),
                escala.px(20), escala.px(16 if con_pie else 20))
            ws_layout.setSpacing(escala.px(12))

        escala.seguir(workspace, medidas)

        if header is not None:
            ws_layout.addWidget(header)
        if con_pestanas:
            self.stack = SlidingContainer(workspace)
            for _, page in pages:
                self.stack.add_page(page)
            ws_layout.addWidget(self.stack, 1)
        else:
            ws_layout.addWidget(pages[0][1], 1)
        outer.addWidget(workspace, stretch=1)

        if con_pie:
            outer.addWidget(self._build_footer())

        escala.estilo(
            self,
            build_results_stylesheet(self.colors, type(self).__name__)
            + self._banner_qss()
        )

        if con_pestanas:
            # después de la hoja de estilos: el subrayado depende de la letra
            escala.seguir(self.tabbar, self.tabbar.aplicar_escala)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            QApplication.instance().installEventFilter(self)

    def _build_tab_wrap(self, titulos: List[str]) -> QFrame:
        tab_wrap = QFrame(self)
        tab_wrap.setObjectName("tabWrap")
        layout = QVBoxLayout(tab_wrap)

        def medidas():
            tab_wrap.setFixedHeight(escala.px(48))
            layout.setContentsMargins(escala.px(20), escala.px(10), escala.px(20), 0)

        escala.seguir(tab_wrap, medidas)
        self.tabbar = TabBar(titulos, tab_wrap)
        self.tabbar.set_on_change(self._go_to_tab)
        layout.addWidget(self.tabbar)
        return tab_wrap

    def _build_footer(self) -> QFrame:
        footer = QFrame(self)
        footer.setObjectName("footer")
        layout = QHBoxLayout(footer)
        layout.addStretch()
        self.btn_footer = QPushButton(self._footer_text)
        self.btn_footer.setObjectName("nextBtn")
        self.btn_footer.setCursor(Qt.CursorShape.PointingHandCursor)

        def medidas():
            footer.setFixedHeight(escala.px(60))
            layout.setContentsMargins(escala.px(20), 0, escala.px(20), escala.px(16))
            self.btn_footer.setFixedHeight(escala.px(34))
            self.btn_footer.setMinimumWidth(escala.px(110))

        escala.seguir(footer, medidas)
        self.btn_footer.clicked.connect(self.on_footer_clicked)
        layout.addWidget(self.btn_footer)
        return footer

    def on_footer_clicked(self):
        self.accept()

    # --------------------------------------------------------------- resultado
    def make_banner(self, texto: str, ok: bool) -> QLabel:
        """Aviso de resultado (verde o rojo) para pasarlo como ``header``."""
        banner = QLabel(texto, self)
        banner.setObjectName("resultBanner")
        banner.setProperty("ok", ok)
        banner.setWordWrap(True)
        banner.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return banner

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

    # -------------------------------------------------------------- navegación
    def _go_to_tab(self, index: int):
        self.stack.go_to(index)

    def _navigate(self, delta: int):
        """Mueve la pestaña activa con las flechas del teclado (←/→)."""
        nxt = self.tabbar.current() + delta
        if 0 <= nxt < self._n_pages:
            self.tabbar.set_index(nxt)
            self.stack.go_to(nxt)

    def keyPressEvent(self, event):
        if self.tabbar is not None and event.key() == Qt.Key.Key_Left:
            self._navigate(-1)
        elif self.tabbar is not None and event.key() == Qt.Key.Key_Right:
            self._navigate(1)
        else:
            super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        # Las tablas capturan las flechas para moverse entre celdas; las
        # interceptamos aquí primero para que sigan cambiando de pestaña.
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


# --------------------------------------------------------------------------- #
#  Hoja de estilos compartida
# --------------------------------------------------------------------------- #
def build_results_stylesheet(c: dict, root: str) -> str:
    """Hoja de estilos de las ventanas de resultados. ``root`` es el nombre de
    la clase raíz."""
    text = c['text_color']
    table_bg = c['table_bg']
    # filas alternas y cabecera: un tono apenas distinto al fondo de la tabla
    # (más oscuro si es claro, más claro si es oscuro), así no dependen del sistema.
    alt_bg = tint(table_bg, 2)
    header_bg = c['sidebar_bg'] if c['sidebar_bg'] != table_bg else tint(table_bg, 3)
    line = border_for(table_bg)
    muted = MUTED_TEXT if not is_dark(c['sidebar_bg']) else rgba(text, 0.6)
    return f"""
        {root} {{
            background-color: {c['workspace_bg']};
        }}
        #tabWrap {{
            background-color: {c['sidebar_bg']};
            border-bottom: 1px solid {border_for(c['sidebar_bg'])};
        }}
        #workspace {{
            background-color: {c['workspace_bg']};
        }}
        #footer {{
            background-color: {c['workspace_bg']};
        }}
        QPushButton#tabButton {{
            background: transparent;
            border: none;
            color: {muted};
            font-size: 11px;
            padding: 4px 2px;
            min-height: 0;
        }}
        QPushButton#tabButton:hover {{
            color: {text};
        }}
        QPushButton#tabButton:checked {{
            color: {text};
        }}
        #tabUnderline {{
            background-color: {ACCENT};
        }}
        QPushButton#nextBtn {{
            background-color: {c['button_bg']};
            color: {text};
            border: 1px solid rgba(0, 0, 0, 25);
            border-radius: 2px;
            padding: 0 18px;
            font-size: 13px;
        }}
        QPushButton#nextBtn:hover {{
            background-color: {tint(c['button_bg'], 10)};
        }}
        QTableWidget {{
            background-color: {table_bg};
            alternate-background-color: {alt_bg};
            color: {text};
            gridline-color: {line};
            border: 1px solid {line};
            font-size: 13px;
            outline: 0;
        }}
        QTableWidget::item {{
            color: {text};
            padding: 2px 6px;
        }}
        QTableWidget::item:selected,
        QTableWidget::item:selected:active,
        QTableWidget::item:selected:!active {{
            background-color: {c['selection_bg']};
            color: {text};
        }}
        QHeaderView::section {{
            background-color: {header_bg};
            color: {text};
            border: none;
            border-right: 1px solid {line};
            border-bottom: 1px solid {line};
            padding: 5px 8px;
            font-size: 12px;
            font-weight: 600;
        }}
        QTableCornerButton::section {{
            background-color: {header_bg};
            border: none;
        }}
        QLabel#emptyState {{
            color: {rgba(text, 0.6)};
            font-size: 13px;
            font-style: italic;
        }}
        {scrollbar_qss(text)}
        {controls_qss(c)}
    """
