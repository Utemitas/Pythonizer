from PyQt6.QtCore import QSettings

ORG_NAME = "Artesanos Digitales"
APP_NAME = "Pythonizer"

DEFAULT_COLORS = {
    "titlebar_bg": "#3c3c3c",   # barra superior (menú File/View)
    "button_bg": "#3a3d41",     # botones (explorer, hover de tabs, etc.)
    "sidebar_bg": "#252526",    # barra lateral (explorer)
    "workspace_bg": "#1e1e1e",  # área de trabajo (editor)
    "text_color": "#d4d4d4",    # color de letra general
}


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
        self._qs.beginGroup("colors")
        for key in DEFAULT_COLORS:
            value = self._qs.value(key, None)
            if value:
                colors[key] = value
        self._qs.endGroup()
        return colors

    def set_colors(self, colors: dict):
        self._qs.beginGroup("colors")
        for key, value in colors.items():
            self._qs.setValue(key, value)
        self._qs.endGroup()

    def reset_colors(self):
        self.set_colors(DEFAULT_COLORS)

    def sync(self):
        self._qs.sync()
