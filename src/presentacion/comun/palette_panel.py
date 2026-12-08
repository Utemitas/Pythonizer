"""
Panel flotante minimalista (estilo paleta de comandos de VS Code, en modo claro)
que vive DENTRO de la ventana principal y sirve solo para ELEGIR una opción.
Al elegir, el panel se cierra y se ejecuta la acción de esa opción.

    ↑/↓ mover · Enter o clic elegir · Esc o clic fuera cerrar · escribir filtra

Uso:
    panel = PalettePanel(main_window)
    panel.open_menu({
        "Primeros y Siguientes": lambda: ...,   # callable sin argumentos
        "Colección canónica":    lambda: ...,
    })
"""

from typing import Callable, Dict

from PyQt6.QtWidgets import (
    QApplication, QFrame, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QGraphicsDropShadowEffect,
)
from PyQt6.QtCore import Qt, QEvent, QSize
from PyQt6.QtGui import QColor

from presentacion.comun import escala

_ROW_H = 28
_MAX_LIST_ROWS = 8

# Siempre claro, independiente del tema oscuro del editor.
_STYLE = """
    QFrame#palette {
        background-color: #ffffff;
        border: 1px solid #c8c8c8;
        border-radius: 8px;
    }
    QLineEdit#paletteInput {
        background-color: #ffffff;
        color: #1f1f1f;
        border: 1px solid #d0d0d0;
        border-radius: 5px;
        padding: 6px 8px;
        font-size: 13px;
        selection-background-color: #e4e4e4;
        selection-color: #1f1f1f;
    }
    QLineEdit#paletteInput:focus { border: 1px solid #005fb8; }
    QLabel#paletteHint {
        color: #8a8a8a; font-size: 11px; padding: 0 4px;
    }
    QLabel#paletteTitle {
        color: #1f1f1f; font-size: 13px; font-weight: 600; padding: 2px 4px;
    }
    QListWidget#paletteList {
        background: transparent; color: #1f1f1f; border: none; outline: 0;
        font-size: 13px;
    }
    QListWidget#paletteList::item { padding: 0 8px; border-radius: 4px; }
    QListWidget#paletteList::item:hover { background-color: #f2f2f2; }
    QListWidget#paletteList::item:selected,
    QListWidget#paletteList::item:selected:active,
    QListWidget#paletteList::item:selected:!active {
        background-color: #e4e4e4; color: #1f1f1f;
    }
"""


def _margenes(layout) -> None:
    layout.setContentsMargins(escala.px(8), escala.px(8), escala.px(8), escala.px(6))
    layout.setSpacing(escala.px(6))
    layout.activate()


def _ancho(host, minimo: int, maximo: int) -> int:
    """Ancho del panel flotante, sin salirse de la ventana."""
    libre = host.width() - escala.px(40)
    return min(host.width(), max(escala.px(minimo), min(escala.px(maximo), libre)))


class PalettePanel(QFrame):
    def __init__(self, host):
        super().__init__(host)
        self._host = host
        self._options: Dict[str, Callable[[], None]] = {}

        self.setObjectName("palette")
        escala.estilo(self, _STYLE)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(0, 0, 0, 70))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)

        self.input = QLineEdit(self)
        self.input.setObjectName("paletteInput")
        self.input.setPlaceholderText("Elige qué calcular…")
        self.input.textChanged.connect(self._refilter)
        self.input.returnPressed.connect(self._choose_current)
        self.input.installEventFilter(self)
        layout.addWidget(self.input)

        self.list = QListWidget(self)
        self.list.setObjectName("paletteList")
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # el foco se queda en el input
        self.list.setMouseTracking(True)
        self.list.itemClicked.connect(lambda item: self._choose(item.text()))
        layout.addWidget(self.list)

        self.hint = QLabel("↑↓ mover  ·  Enter elegir  ·  Esc cerrar", self)
        self.hint.setObjectName("paletteHint")
        layout.addWidget(self.hint)

        self.hide()
        escala.seguir(self, self._aplicar_escala)

    def _aplicar_escala(self):
        _margenes(self.layout())
        if self.isVisible():
            self._refilter(self.input.text())     # filas y tamaño nuevos

    # ------------------------------------------------------------- API
    def open_menu(self, options: Dict[str, Callable[[], None]],
                  placeholder: str = "Elige qué calcular…"):
        self._options = dict(options)
        self.input.setPlaceholderText(placeholder)
        self.input.blockSignals(True)
        self.input.clear()
        self.input.blockSignals(False)
        self._refilter("")
        self.show()
        self.raise_()
        self._reposition()
        # clic fuera cierra; también seguimos el tamaño de la ventana
        QApplication.instance().removeEventFilter(self)
        QApplication.instance().installEventFilter(self)
        self.input.setFocus()

    def close_panel(self):
        if not self.isVisible():
            return
        QApplication.instance().removeEventFilter(self)
        self.hide()
        self._host.setFocus()

    # ----------------------------------------------------------- lógica
    def _refilter(self, texto: str):
        texto = texto.strip().lower()
        self.list.clear()
        for nombre in self._options:
            if texto in nombre.lower():
                item = QListWidgetItem(nombre)
                item.setSizeHint(QSize(0, escala.px(_ROW_H)))  # el padding del estilo no define la altura
                self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)
        self._reposition()

    def _choose_current(self):
        item = self.list.currentItem()
        if item is not None:
            self._choose(item.text())

    def _choose(self, nombre: str):
        accion = self._options.get(nombre)
        if accion is None:
            return
        self.close_panel()   # primero se cierra, para que la ventana nueva quede al frente
        accion()

    def _move(self, delta: int):
        n = self.list.count()
        if n:
            self.list.setCurrentRow(max(0, min(n - 1, self.list.currentRow() + delta)))

    # ------------------------------------------------------- geometría
    def _reposition(self):
        host = self._host
        ancho = _ancho(host, 320, 520)
        filas = max(1, min(self.list.count(), _MAX_LIST_ROWS))
        self.list.setFixedHeight(filas * escala.px(_ROW_H) + escala.px(4))

        self.setFixedWidth(ancho)
        self.setFixedHeight(self.layout().sizeHint().height())
        x = (host.width() - ancho) // 2
        margen = escala.px(6)
        y = host.menuBar().height() + margen if hasattr(host, "menuBar") else margen
        self.move(max(0, x), y)

    # --------------------------------------------------------- eventos
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_panel()
            return
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        et = event.type()

        # ↑/↓ en la caja de texto mueven la lista sin perder el foco
        if obj is self.input and et == QEvent.Type.KeyPress:
            if event.key() == Qt.Key.Key_Down:
                self._move(1)
                return True
            if event.key() == Qt.Key.Key_Up:
                self._move(-1)
                return True

        if not self.isVisible():
            return super().eventFilter(obj, event)

        # clic fuera del panel lo cierra (sin consumir el clic)
        if et == QEvent.Type.MouseButtonPress:
            gp = event.globalPosition().toPoint()
            if not self.rect().contains(self.mapFromGlobal(gp)):
                self.close_panel()
            return False

        # mantener centrado si cambia el tamaño de la ventana principal
        if obj is self._host and et == QEvent.Type.Resize:
            self._reposition()

        return super().eventFilter(obj, event)


class NamePrompt(QFrame):
    """Cuadro flotante (mismo estilo claro que PalettePanel) para pedir un nombre:
    reemplaza al QInputDialog, que heredaba los colores del explorador.

        prompt = NamePrompt(main_window)
        prompt.ask("Nuevo archivo", "NuevoArchivo.java",
                   validar=lambda t: "Ya existe" if existe(t) else None,
                   al_aceptar=lambda t: crear(t))

    Enter acepta (si ``validar`` devuelve un texto, se muestra como error y el
    cuadro sigue abierto); Esc o clic fuera cancelan.
    """

    _ERROR = "color: #c42b1c; font-size: 11px; padding: 0 4px;"

    def __init__(self, host):
        super().__init__(host)
        self._host = host
        self._validar = None
        self._al_aceptar = None

        self.setObjectName("palette")
        escala.estilo(self, _STYLE)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(0, 0, 0, 70))
        self.setGraphicsEffect(shadow)

        layout = QVBoxLayout(self)

        self.title = QLabel(self)
        self.title.setObjectName("paletteTitle")
        layout.addWidget(self.title)

        self.input = QLineEdit(self)
        self.input.setObjectName("paletteInput")
        self.input.returnPressed.connect(self._submit)
        self.input.textChanged.connect(lambda _: self._set_hint())
        layout.addWidget(self.input)

        self.hint = QLabel(self)
        self.hint.setObjectName("paletteHint")
        layout.addWidget(self.hint)

        self.hide()
        escala.seguir(self, self._aplicar_escala)

    def _aplicar_escala(self):
        _margenes(self.layout())
        if self.hint.styleSheet():
            self.hint.setStyleSheet(escala.qss(self._ERROR))
        if self.isVisible():
            self._reposition()

    # ------------------------------------------------------------- API
    def ask(self, titulo, inicial="", validar=None, al_aceptar=None,
            confirmar="crear"):
        self._validar = validar
        self._al_aceptar = al_aceptar
        self._confirmar = confirmar
        self.title.setText(titulo)
        self.input.setText(inicial)
        self._set_hint()

        self.show()
        self.raise_()
        self._reposition()
        QApplication.instance().removeEventFilter(self)
        QApplication.instance().installEventFilter(self)
        self.input.setFocus()
        # seleccionar el nombre sin la extensión: se puede teclear encima directo
        punto = inicial.rfind(".")
        self.input.setSelection(0, punto if punto > 0 else len(inicial))

    def close_panel(self):
        if not self.isVisible():
            return
        QApplication.instance().removeEventFilter(self)
        self.hide()
        self._host.setFocus()

    # ----------------------------------------------------------- lógica
    def _set_hint(self, error: str = ""):
        if error:
            self.hint.setStyleSheet(escala.qss(self._ERROR))
            self.hint.setText(error)
        else:
            self.hint.setStyleSheet("")  # vuelve al estilo gris del panel
            self.hint.setText(f"Enter {self._confirmar}  ·  Esc cancelar")

    def _submit(self):
        texto = self.input.text().strip()
        error = self._validar(texto) if self._validar else (
            None if texto else "Escribe un nombre.")
        if error:
            self._set_hint(error)
            return
        al_aceptar = self._al_aceptar
        self.close_panel()
        if al_aceptar:
            al_aceptar(texto)

    # ------------------------------------------------------- geometría
    def _reposition(self):
        host = self._host
        ancho = _ancho(host, 300, 440)
        self.setFixedWidth(ancho)
        self.setFixedHeight(self.layout().sizeHint().height())
        x = (host.width() - ancho) // 2
        margen = escala.px(6)
        y = host.menuBar().height() + margen if hasattr(host, "menuBar") else margen
        self.move(max(0, x), y)

    # --------------------------------------------------------- eventos
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close_panel()
            return
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        if not self.isVisible():
            return super().eventFilter(obj, event)

        et = event.type()
        if et == QEvent.Type.MouseButtonPress:
            gp = event.globalPosition().toPoint()
            if not self.rect().contains(self.mapFromGlobal(gp)):
                self.close_panel()
            return False

        if obj is self._host and et == QEvent.Type.Resize:
            self._reposition()

        return super().eventFilter(obj, event)