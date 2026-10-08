from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QColor

ORG_NAME = "Artesanos Digitales"
APP_NAME = "Pythonizer"

# Súbelo cuando cambien/agreguen claves en DEFAULT_COLORS: los colores
# guardados con una versión anterior se ignoran y se usan los nuevos defaults
# (así nadie se queda con una mezcla rara de tema oscuro viejo + claves nuevas).
COLORS_VERSION = 2

DEFAULT_COLORS = {
    "titlebar_bg": "#dddddd",   # barra superior (menú File/View)
    "button_bg": "#e0e0e0",     # botones / hover (explorer, menús, tabs)
    "sidebar_bg": "#f3f3f3",    # barra lateral (explorer)
    "workspace_bg": "#ffffff",  # área de trabajo (editor)
    "text_color": "#2b2b2b",    # color de letra general
    "selection_bg": "#cfe3f8",  # archivo seleccionado / texto seleccionado / fila de tabla
    "table_bg": "#ececec",      # fondo de las tablas (tokens, símbolos, errores)
}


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