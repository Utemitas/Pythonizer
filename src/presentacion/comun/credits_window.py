from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt

from presentacion.comun import escala

class credits_window(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Credits")
        escala.seguir(self, lambda: self.setFixedSize(escala.px(400), escala.px(300)))

        # Create a layout for the credits window
        layout = QVBoxLayout()

        # Add credits information
        credits_label = QLabel(
            "Pythonizer\n\n"
            "Developed by: \n"
            "- Esteban de Jesús Santiago Torres\n"
            "- Isaac Herrera Hernández\n"
            "- Kiran Isaac Hernández Flores\n"
            "- Claude by Anthropic\n"
            "- ...\n"
            "\n"
            "Version: 1.0.0\n"
            "© 2026 Universidad Tecnológica de la Mixteca\n"
            "All rights reserved."
        )
        credits_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(credits_label)

        self.setLayout(layout)