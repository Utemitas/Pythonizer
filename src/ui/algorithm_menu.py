"""
Menú para elegir qué algoritmo mostrar al ejecutar (F5 / botón play) un .txt
con una gramática.

Uso:
    menu = AlgorithmMenu(parent, ["Primeros", "Siguientes", "Gramática"], colors)
    if menu.exec() == QDialog.DialogCode.Accepted:
        print(menu.selected)   # texto de la opción elegida

Navegación: flechas ↑/↓ para moverse, Enter o clic para elegir, Esc para cancelar.
"""

from typing import List, Optional

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QListWidget, QListWidgetItem
from PyQt6.QtCore import Qt

from ui.settings import AppSettings, with_defaults, rgba


class AlgorithmMenu(QDialog):
    def __init__(self, parent=None, options: List[str] = None, colors: dict = None,
                 title: str = "¿Qué quieres calcular?"):
        super().__init__(parent)
        self.selected: Optional[str] = None
        self.colors = with_defaults(colors) if colors else AppSettings().get_colors()

        self.setWindowTitle("Pythonizer — Gramática")
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
        )
        self.setModal(True)
        self.setFixedWidth(320)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(12)

        header = QLabel(title, self)
        header.setObjectName("menuTitle")
        layout.addWidget(header)

        self.list = QListWidget(self)
        self.list.setObjectName("menuList")
        self.list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.list.setMouseTracking(True)
        for text in (options or []):
            self.list.addItem(QListWidgetItem(text))
        if self.list.count():
            self.list.setCurrentRow(0)
        row_h = self.list.sizeHintForRow(0) if self.list.count() else 30
        self.list.setFixedHeight(row_h * max(self.list.count(), 1) + 8)
        layout.addWidget(self.list)

        # Un clic elige; Enter/Return también (se maneja en keyPressEvent para
        # no depender de si la plataforma activa con clic simple o doble).
        self.list.itemClicked.connect(self._on_item_clicked)
        self.list.setFocus()

        self._apply_colors()

    # ------------------------------------------------------------ elección
    def _choose(self, item: Optional[QListWidgetItem]):
        if item is None or self.selected is not None:
            return
        self.selected = item.text()
        self.accept()

    def _on_item_clicked(self, item: QListWidgetItem):
        self._choose(item)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._choose(self.list.currentItem())
            return
        if event.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down) and not self.list.hasFocus():
            # por si el foco quedó fuera de la lista: mover la selección a mano
            paso = -1 if event.key() == Qt.Key.Key_Up else 1
            fila = max(0, min(self.list.count() - 1, self.list.currentRow() + paso))
            self.list.setCurrentRow(fila)
            self.list.setFocus()
            return
        super().keyPressEvent(event)

    # -------------------------------------------------------------- colores
    def _apply_colors(self):
        c = self.colors
        text = c["text_color"]
        self.setStyleSheet(f"""
            AlgorithmMenu {{ background-color: {c['workspace_bg']}; }}
            QLabel#menuTitle {{
                color: {text}; font-size: 14px; font-weight: 600;
            }}
            QListWidget#menuList {{
                background-color: {c['sidebar_bg']};
                color: {text};
                border: 1px solid {rgba(text, 0.25)};
                border-radius: 8px;
                padding: 4px;
                outline: 0;
                font-size: 13px;
            }}
            QListWidget#menuList::item {{
                padding: 8px 10px;
                border-radius: 6px;
            }}
            QListWidget#menuList::item:hover {{
                background-color: {c['button_bg']};
            }}
            QListWidget#menuList::item:selected,
            QListWidget#menuList::item:selected:active,
            QListWidget#menuList::item:selected:!active {{
                background-color: {c['selection_bg']};
                color: {text};
            }}
        """)