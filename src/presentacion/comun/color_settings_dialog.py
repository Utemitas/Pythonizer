from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QDialogButtonBox, QColorDialog, QWidget
)
from PyQt6.QtGui import QColor
from PyQt6.QtCore import Qt, pyqtSignal

from presentacion.comun import escala

ROWS = [
    ("titlebar_bg", "Barra superior"),
    ("button_bg", "Botones"),
    ("sidebar_bg", "Barra lateral"),
    ("workspace_bg", "Área de trabajo"),
    ("text_color", "Color de letra"),
    ("selection_bg", "Selección (archivo, texto, filas)"),
    ("table_bg", "Tablas (tokens, símbolos, errores)"),
]


class ColorSwatch(QPushButton):
    def __init__(self, color_hex: str, parent=None):
        super().__init__(parent)
        escala.seguir(self, lambda: self.setFixedSize(escala.px(60), escala.px(26)))
        self.set_color(color_hex)

    def set_color(self, color_hex: str):
        self.color_hex = color_hex
        escala.estilo(
            self,
            f"background-color: {color_hex}; border: 1px solid #cecece; border-radius: 2px;"
        )


class ColorSettingsDialog(QDialog):
    # se emite cada vez que un color cambia, para previsualizar en vivo
    colorsPreview = pyqtSignal(dict)

    def __init__(self, current_colors: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Personalizar colores")
        escala.seguir(self, lambda: self.setMinimumWidth(escala.px(360)))
        self.colors = dict(current_colors)
        self.swatches: dict[str, ColorSwatch] = {}

        layout = QVBoxLayout(self)

        for key, label_text in ROWS:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)

            label = QLabel(label_text)
            escala.seguir(label, lambda w=label: w.setMinimumWidth(escala.px(150)))
            row_layout.addWidget(label)
            row_layout.addStretch()

            swatch = ColorSwatch(self.colors.get(key, "#000000"))
            swatch.clicked.connect(lambda _, k=key: self._pick_color(k))
            self.swatches[key] = swatch
            row_layout.addWidget(swatch)

            layout.addWidget(row)

        # botones: Reset / OK / Cancel / Apply
        btn_row = QHBoxLayout()
        self.btn_reset = QPushButton("Restablecer valores por defecto")
        self.btn_reset.clicked.connect(self._reset_defaults)
        btn_row.addWidget(self.btn_reset)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Apply
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(
            lambda: self.colorsPreview.emit(self.colors)
        )
        layout.addWidget(buttons)

    def _pick_color(self, key: str):
        initial = QColor(self.colors.get(key, "#000000"))
        color = QColorDialog.getColor(initial, self, f"Elegir color: {key}")
        if color.isValid():
            hex_color = color.name()
            self.colors[key] = hex_color
            self.swatches[key].set_color(hex_color)
            self.colorsPreview.emit(self.colors)  # previsualización en vivo

    def _reset_defaults(self):
        from presentacion.comun.settings import DEFAULT_COLORS
        self.colors = dict(DEFAULT_COLORS)
        for key, swatch in self.swatches.items():
            swatch.set_color(self.colors[key])
        self.colorsPreview.emit(self.colors)

    def result_colors(self) -> dict:
        return self.colors