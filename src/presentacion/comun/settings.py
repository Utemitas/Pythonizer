import json

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QColor, QPalette

ORG_NAME = "Artesanos Digitales"
APP_NAME = "Pythonizer"

# Súbelo cuando cambien/agreguen claves en DEFAULT_COLORS: los colores
# guardados con una versión anterior se ignoran y se usan los nuevos defaults
# (así nadie se queda con una mezcla rara de tema oscuro viejo + claves nuevas).
COLORS_VERSION = 4

# Valores tomados del tema "Light Modern" de VS Code (el claro por defecto).
DEFAULT_COLORS = {
    "titlebar_bg": "#f8f8f8",   # barra superior (menú File/View)
    "button_bg": "#e5e5e5",     # botones / hover (explorer, menús, tabs)
    "sidebar_bg": "#f8f8f8",    # barra lateral (explorer)
    "workspace_bg": "#ffffff",  # área de trabajo (editor)
    "text_color": "#3b3b3b",    # color de letra general
    "selection_bg": "#e4e4e4",  # archivo seleccionado / texto seleccionado / fila de tabla
    "table_bg": "#ffffff",      # fondo de las tablas (tokens, símbolos, errores)
}

# Colores fijos de VS Code (no configurables): acento azul y bordes.
ACCENT = "#005fb8"         # focusBorder / tab activa / botón principal
ACCENT_HOVER = "#0258a8"
BORDER = "#e5e5e5"         # separadores entre paneles
MUTED_TEXT = "#868686"     # pestañas inactivas, textos secundarios


# ---------------------------------------------------------------------- #
# utilidades de color (compartidas por toda la UI)

def is_dark(color_hex: str) -> bool:
    return QColor(color_hex).lightness() < 128


def tint(color_hex: str, percent: int = 8) -> str:
    """Devuelve un tono ligeramente distinto: más oscuro si el color es claro,
    más claro si es oscuro. Sirve para filas alternas, cabeceras, línea actual."""
    c = QColor(color_hex)
    factor = 100 + percent
    return (c.darker(factor) if not is_dark(color_hex) else c.lighter(factor)).name()


def rgba(color_hex: str, alpha: float) -> str:
    """'rgba(r, g, b, a)' para hojas de estilo Qt (alpha 0.0–1.0 → 0–255)."""
    c = QColor(color_hex)
    return f"rgba({c.red()}, {c.green()}, {c.blue()}, {int(alpha * 255)})"


def mix(color_a: str, color_b: str, amount: float) -> str:
    """Mezcla ``amount`` (0.0–1.0) de color_a sobre color_b."""
    a, b = QColor(color_a), QColor(color_b)
    return QColor(
        round(a.red() * amount + b.red() * (1 - amount)),
        round(a.green() * amount + b.green() * (1 - amount)),
        round(a.blue() * amount + b.blue() * (1 - amount)),
    ).name()


def border_for(bg_hex: str) -> str:
    """Borde entre paneles: el gris de VS Code en temas claros, uno derivado en oscuros."""
    return BORDER if not is_dark(bg_hex) else tint(bg_hex, 40)


def scrollbar_qss(text_color: str) -> str:
    """Barras de desplazamiento al estilo VS Code: finas, sin flechas, sin fondo."""
    return f"""
        QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; border: none; }}
        QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0; border: none; }}
        QScrollBar::handle:vertical {{ background: {rgba(text_color, 0.28)}; min-height: 24px; }}
        QScrollBar::handle:horizontal {{ background: {rgba(text_color, 0.28)}; min-width: 24px; }}
        QScrollBar::handle:hover {{ background: {rgba(text_color, 0.45)}; }}
        QScrollBar::handle:pressed {{ background: {rgba(text_color, 0.6)}; }}
        QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; border: none; }}
        QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    """


def controls_qss(c: dict) -> str:
    """Botones, campos de texto, tooltips y diálogos al estilo VS Code.
    El botón por defecto de cada diálogo (OK, Sí…) es el azul principal."""
    text, button_bg, bg = c["text_color"], c["button_bg"], c["workspace_bg"]
    return f"""
        QDialog, QMessageBox {{ background-color: {bg}; }}
        QDialog QLabel, QMessageBox QLabel {{ color: {text}; font-size: 13px; }}
        QPushButton {{
            background-color: {button_bg}; color: {text};
            border: 1px solid rgba(0, 0, 0, 25); border-radius: 2px;
            padding: 4px 14px; min-height: 18px; font-size: 13px;
        }}
        QPushButton:hover {{ background-color: {tint(button_bg, 10)}; }}
        QPushButton:pressed {{ background-color: {tint(button_bg, 16)}; }}
        QPushButton:default {{ background-color: {ACCENT}; color: #ffffff; }}
        QPushButton:default:hover {{ background-color: {ACCENT_HOVER}; }}
        QPushButton:focus {{ outline: none; }}
        QLineEdit {{
            background-color: {bg}; color: {text};
            border: 1px solid #cecece; border-radius: 2px; padding: 3px 6px;
            selection-background-color: {c["selection_bg"]}; selection-color: {text};
        }}
        QLineEdit:focus {{ border: 1px solid {ACCENT}; }}
        QToolTip {{
            background-color: #f8f8f8; color: {text};
            border: 1px solid #c8c8c8; padding: 2px 4px;
        }}
    """


def vscode_light_palette() -> QPalette:
    """Paleta clara fija para la app: sin ella, Fusion toma la del escritorio
    (p. ej. Breeze Dark) y los diálogos/tooltips sin hoja de estilos salen oscuros."""
    pal = QPalette()
    roles = {
        QPalette.ColorRole.Window: "#f8f8f8",
        QPalette.ColorRole.WindowText: "#3b3b3b",
        QPalette.ColorRole.Base: "#ffffff",
        QPalette.ColorRole.AlternateBase: "#f8f8f8",
        QPalette.ColorRole.Text: "#3b3b3b",
        QPalette.ColorRole.Button: "#e5e5e5",
        QPalette.ColorRole.ButtonText: "#3b3b3b",
        QPalette.ColorRole.BrightText: "#ffffff",
        QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: "#ffffff",
        QPalette.ColorRole.ToolTipBase: "#f8f8f8",
        QPalette.ColorRole.ToolTipText: "#3b3b3b",
        QPalette.ColorRole.PlaceholderText: "#767676",
        QPalette.ColorRole.Link: ACCENT,
        QPalette.ColorRole.Light: "#ffffff",
        QPalette.ColorRole.Midlight: "#f0f0f0",
        QPalette.ColorRole.Mid: "#cecece",
        QPalette.ColorRole.Dark: "#a0a0a0",
        QPalette.ColorRole.Shadow: "#808080",
    }
    for role, color in roles.items():
        pal.setColor(role, QColor(color))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        pal.setColor(QPalette.ColorGroup.Disabled, role, QColor("#a0a0a0"))
    return pal


def with_defaults(colors: dict | None) -> dict:
    """Completa con los defaults cualquier clave que falte."""
    merged = dict(DEFAULT_COLORS)
    if colors:
        merged.update({k: v for k, v in colors.items() if v})
    return merged


class AppSettings:
    def __init__(self):
        self._qs = QSettings(ORG_NAME, APP_NAME)

    # ---------------------------------------------------------------- #
    # última carpeta abierta

    def get_last_folder(self) -> str | None:
        value = self._qs.value("last_folder", None)
        return value if value else None

    def set_last_folder(self, path: str | None):
        if path:
            self._qs.setValue("last_folder", path)
        else:
            self._qs.remove("last_folder")

    # ---------------------------------------------------------------- #
    # zoom de la interfaz (1.0 = 100 %)

    def get_zoom(self) -> float:
        try:
            return float(self._qs.value("zoom", 1.0))
        except (TypeError, ValueError):
            return 1.0

    def set_zoom(self, factor: float):
        self._qs.setValue("zoom", factor)

    # ---------------------------------------------------------------- #
    # sesión: ventana, pestañas abiertas y última tarea

    def get_carpeta_guardado(self) -> str:
        """Última carpeta donde se guardó una traducción."""
        return self._qs.value("transpilador/carpeta", "", type=str)

    def set_carpeta_guardado(self, carpeta: str) -> None:
        self._qs.setValue("transpilador/carpeta", carpeta)

    def get_session(self) -> dict:
        try:
            sesion = json.loads(self._qs.value("session", "") or "{}")
        except (TypeError, ValueError):
            return {}
        return sesion if isinstance(sesion, dict) else {}

    def set_session(self, sesion: dict):
        self._qs.setValue("session", json.dumps(sesion))

    # ---------------------------------------------------------------- #
    # colores del tema

    def get_colors(self) -> dict:
        colors = dict(DEFAULT_COLORS)
        try:
            version = int(self._qs.value("colors_version", 0))
        except (TypeError, ValueError):
            version = 0
        if version != COLORS_VERSION:
            return colors  # colores guardados de una versión vieja: ignorar

        self._qs.beginGroup("colors")
        for key in DEFAULT_COLORS:
            value = self._qs.value(key, None)
            if value:
                colors[key] = value
        self._qs.endGroup()
        return colors

    def set_colors(self, colors: dict):
        self._qs.setValue("colors_version", COLORS_VERSION)
        self._qs.beginGroup("colors")
        for key, value in colors.items():
            self._qs.setValue(key, value)
        self._qs.endGroup()

    def reset_colors(self):
        self.set_colors(DEFAULT_COLORS)

    def sync(self):
        self._qs.sync()