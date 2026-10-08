import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QToolButton,
    QTreeView, QInputDialog, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal, QDir
from PyQt6.QtGui import QIcon, QFileSystemModel

from ui.settings import DEFAULT_COLORS, rgba


class JavaFileSystemModel(QFileSystemModel):
    #Modelo de archivos que solo muestra carpetas y archivos .java / .txt.
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setNameFilters(["*.java", "*.txt"])
        self.setNameFilterDisables(False)  # oculta en vez de solo deshabilitar
        self.setFilter(
            QDir.Filter.AllDirs | QDir.Filter.Files
            | QDir.Filter.NoDotAndDotDot
        )


class ExplorerPanel(QWidget):
    fileOpened = pyqtSignal(str)          # emitido al doble click en un .java o .txt
    rootChanged = pyqtSignal(str)         # emitido al abrir una carpeta nueva

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root_path = None

        self.model = JavaFileSystemModel()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # --- título + botones ---
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 6, 8, 6)

        title = QLabel("EXPLORER")
        title.setStyleSheet("color: #555555; font-weight: 600; font-size: 11px; letter-spacing: 1px;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        layout.addWidget(header)

        toolbar = QWidget()
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(8, 0, 8, 4)
        toolbar_layout.setSpacing(4)
        toolbar_layout.addStretch()

        self.btn_new_file = self._make_button("📄", "Nuevo archivo", self._on_new_file)
        self.btn_new_folder = self._make_button("📁", "Nueva carpeta", self._on_new_folder)
        self.btn_refresh = self._make_button("⟳", "Refrescar explorador", self._on_refresh)
        self.btn_collapse_all = self._make_button("▭", "Colapsar carpetas", self._on_collapse_all)

        for b in (self.btn_new_file, self.btn_new_folder, self.btn_refresh, self.btn_collapse_all):
            toolbar_layout.addWidget(b)

        layout.addWidget(toolbar)

        # --- árbol ---
        self.tree = QTreeView()
        self.tree.setModel(self.model)
        self.tree.setHeaderHidden(True)
        # Ocultar columnas de tamaño/tipo/fecha, solo queremos el nombre
        for col in range(1, 4):
            self.tree.hideColumn(col)
        self.tree.setAnimated(True)
        # Solo permitir renombrar con F2 (EditKeyPressed). Si dejamos el
        # trigger por defecto (DoubleClicked), Qt entra en modo "renombrar"
        # al hacer doble clic y el archivo nunca llega a abrirse.
        self.tree.setEditTriggers(QTreeView.EditTrigger.EditKeyPressed)
        # Usamos "activated" en vez de (o además de) "doubleClicked":
        # activated cubre doble clic, Enter, y también un clic si el
        # entorno de escritorio del usuario tiene activada la opción de
        # "abrir con un solo clic" (común en algunas configuraciones de
        # GNOME/KDE). Es la forma robusta multiplataforma de manejar esto.
        self.tree.activated.connect(self._on_activate)
        self.tree.doubleClicked.connect(self._on_activate)
        layout.addWidget(self.tree)

        self.title_label = title
        self.apply_colors(DEFAULT_COLORS)

    # ------------------------------------------------------------------ #
    # helpers

    def _make_button(self, text: str, tooltip: str, slot) -> QToolButton:
        btn = QToolButton()
        btn.setText(text)
        btn.setToolTip(tooltip)
        btn.setAutoRaise(True)
        btn.setFixedSize(26, 26)
        btn.clicked.connect(slot)
        return btn

    def apply_colors(self, colors: dict):
        """colors: sidebar_bg, button_bg, text_color, selection_bg"""
        sidebar_bg = colors.get("sidebar_bg", DEFAULT_COLORS["sidebar_bg"])
        button_bg = colors.get("button_bg", DEFAULT_COLORS["button_bg"])
        text_color = colors.get("text_color", DEFAULT_COLORS["text_color"])
        selection_bg = colors.get("selection_bg", DEFAULT_COLORS["selection_bg"])

        self.setStyleSheet(f"""
            QWidget {{ background-color: {sidebar_bg}; }}
            QTreeView {{
                background-color: {sidebar_bg};
                color: {text_color};
                border: none;
                font-size: 13px;
                outline: 0;
            }}
            QTreeView::item:hover {{ background-color: {button_bg}; color: {text_color}; }}
            QTreeView::item:selected,
            QTreeView::item:selected:active,
            QTreeView::item:selected:!active {{
                background-color: {selection_bg};
                color: {text_color};
            }}
            QToolButton {{ color: {text_color}; border-radius: 4px; font-size: 13px; }}
            QToolButton:hover {{ background-color: {button_bg}; }}
            QLabel {{ background-color: transparent; }}
            QToolTip {{
                background-color: {sidebar_bg}; color: {text_color};
                border: 1px solid {rgba(text_color, 0.3)};
            }}
        """)
        self.title_label.setStyleSheet(
            f"color: {text_color}; font-weight: 600; font-size: 11px; letter-spacing: 1px; background: transparent;"
        )

    def current_root_folder(self) -> str | None:
        """Carpeta raíz actualmente abierta en el explorer (o None)."""
        return self._root_path

    def current_directory(self) -> str | None:
        """Devuelve la carpeta actualmente seleccionada, o la raíz si no hay selección."""
        idx = self.tree.currentIndex()
        if idx.isValid():
            path = self.model.filePath(idx)
            return path if os.path.isdir(path) else os.path.dirname(path)
        return self._root_path

    # ------------------------------------------------------------------ #
    # API pública

    def open_folder(self, path: str):
        self._root_path = path
        self.model.setRootPath(path)
        self.tree.setRootIndex(self.model.index(path))
        self.rootChanged.emit(path)

    def open_folder_dialog(self):
        path = QFileDialog.getExistingDirectory(self, "Abrir carpeta")
        if path:
            self.open_folder(path)

    def open_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir archivo", "",
            "Archivos soportados (*.java *.txt);;Java Files (*.java);;Text Files (*.txt)")
        if path:
            self.open_folder(os.path.dirname(path))
            self.fileOpened.emit(path)

    # ------------------------------------------------------------------ #
    # slots

    def _on_activate(self, index):
        path = self.model.filePath(index)
        if os.path.isfile(path) and path.lower().endswith((".java", ".txt")):
            self.fileOpened.emit(path)

    def _on_new_file(self):
        base_dir = self.current_directory()
        if not base_dir:
            QMessageBox.information(self, "Sin carpeta", "Primero abre una carpeta (File → Open Folder).")
            return
        name, ok = QInputDialog.getText(self, "Nuevo archivo", "Nombre del archivo:", text="NuevoArchivo.java")
        if ok and name:
            if not name.lower().endswith((".java", ".txt")):
                name += ".java"
            full_path = os.path.join(base_dir, name)
            if os.path.exists(full_path):
                QMessageBox.warning(self, "Ya existe", "Ese archivo ya existe.")
                return
            with open(full_path, "w", encoding="utf-8") as f:
                f.write("")
            self.fileOpened.emit(full_path)

    def _on_new_folder(self):
        base_dir = self.current_directory()
        if not base_dir:
            QMessageBox.information(self, "Sin carpeta", "Primero abre una carpeta (File → Open Folder).")
            return
        name, ok = QInputDialog.getText(self, "Nueva carpeta", "Nombre de la carpeta:")
        if ok and name:
            full_path = os.path.join(base_dir, name)
            try:
                os.makedirs(full_path, exist_ok=False)
            except FileExistsError:
                QMessageBox.warning(self, "Ya existe", "Esa carpeta ya existe.")

    def _on_refresh(self):
        if self._root_path:
            # Forzar refresco: reasignar rootPath re-lee el directorio
            self.model.setRootPath("")
            self.model.setRootPath(self._root_path)
            self.tree.setRootIndex(self.model.index(self._root_path))

    def _on_collapse_all(self):
        self.tree.collapseAll()