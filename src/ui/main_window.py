import os
from PyQt6.QtWidgets import (
    QMainWindow, QSplitter, QTabWidget, QToolButton,
    QFileDialog, QMessageBox, QDialog
)
from PyQt6.QtCore import Qt, QSize, QPoint
from PyQt6.QtGui import QAction, QKeySequence, QIcon, QPixmap, QPainter, QPolygon, QColor

from ui.explorer_panel import ExplorerPanel
from ui.editor_widget import CodeEditor
from ui.settings import AppSettings
from ui.color_settings_dialog import ColorSettingsDialog
from ui.credits_window import credits_window
from anaLEX.motor.lexer import Lexer
from ui.show_tables import LexerWindow


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pythonizer — Java to Python Transpiler")
        self.resize(1300, 850)

        self._open_tabs: dict[str, int] = {}  # path -> tab index
        self._lexer_window: LexerWindow | None = None
        self.settings = AppSettings()
        self.colors = self.settings.get_colors()
        self.lexer = Lexer()

        self._build_ui()
        self._build_menus()
        self._build_run_button()
        self.apply_theme(self.colors)
        self._restore_last_folder()

    # ------------------------------------------------------------------ #
    # construcción de UI

    def _build_ui(self):
        self.explorer = ExplorerPanel()
        self.explorer.fileOpened.connect(self.open_file)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.explorer)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([260, 1040])

        self.setCentralWidget(splitter)
        self._splitter = splitter

    def _build_menus(self):
        menubar = self.menuBar()

        # --- File ---
        file_menu = menubar.addMenu("File")

        act_open_folder = QAction("Open Folder…", self)
        act_open_folder.setShortcut(QKeySequence("Ctrl+K Ctrl+O"))
        act_open_folder.triggered.connect(self.explorer.open_folder_dialog)
        file_menu.addAction(act_open_folder)

        act_open_file = QAction("Open File…", self)
        act_open_file.setShortcut(QKeySequence.StandardKey.Open)
        act_open_file.triggered.connect(self.explorer.open_file_dialog)
        file_menu.addAction(act_open_file)

        file_menu.addSeparator()

        act_save = QAction("Save", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self.save_current_file)
        file_menu.addAction(act_save)

        act_save_as = QAction("Save As…", self)
        act_save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        act_save_as.triggered.connect(self.save_current_file_as)
        file_menu.addAction(act_save_as)

        file_menu.addSeparator()

        act_exit = QAction("Exit", self)
        act_exit.setShortcut(QKeySequence.StandardKey.Quit)
        act_exit.triggered.connect(self.close)
        file_menu.addAction(act_exit)

        # --- View ---
        view_menu = menubar.addMenu("View")

        self.act_toggle_explorer = QAction("Toggle Explorer", self)
        self.act_toggle_explorer.setShortcut(QKeySequence("Ctrl+B"))
        self.act_toggle_explorer.triggered.connect(self._toggle_explorer)
        view_menu.addAction(self.act_toggle_explorer)

        view_menu.addSeparator()

        act_colors = QAction("Colors…", self)
        act_colors.triggered.connect(self._open_color_dialog)
        view_menu.addAction(act_colors)
        
        
        # --- Credits ---
        credits_menu = menubar.addMenu("Credits")
        self.act_credits = QAction("Show credits", self)
        self.act_credits.triggered.connect(self._show_credits)
        credits_menu.addAction(self.act_credits)

    # ------------------------------------------------------------------ #
    # botón "play" (transpilar) en la esquina superior derecha

    def _build_run_button(self):
        self.run_button = QToolButton()
        self.run_button.setToolTip("Transpile (Java → Python)")
        self.run_button.setIconSize(QSize(16, 16))
        self.run_button.setFixedSize(30, 26)
        self.run_button.setAutoRaise(True)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.clicked.connect(self._on_run_clicked)
        self.menuBar().setCornerWidget(self.run_button, Qt.Corner.TopRightCorner)
        self._update_run_icon("#3fb950")  # verde por defecto

    def _update_run_icon(self, color_hex: str):
        size = 16
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(color_hex))
        painter.setPen(Qt.PenStyle.NoPen)
        triangle = QPolygon([QPoint(3, 1), QPoint(3, size - 1), QPoint(size - 1, size // 2)])
        painter.drawPolygon(triangle)
        painter.end()
        self.run_button.setIcon(QIcon(pix))

    def _on_run_clicked(self):
        editor = self._current_editor()
        if editor is None:
            QMessageBox.information(self, "Sin archivo", "Abre un archivo .java primero.")
            return

        if self._lexer_window is not None and self._lexer_window.isVisible():
            self._lexer_window.raise_()
            self._lexer_window.activateWindow()
            return

        code = editor.toPlainText()
        self.lexer._reiniciar()
        self.lexer.lexerFuente(code)
        self._lexer_window = LexerWindow(None, self.lexer.reporte())
        self._lexer_window.show()
        self._lexer_window.raise_()
        self._lexer_window.activateWindow()

    # ------------------------------------------------------------------ #
    # tema / colores

    def apply_theme(self, colors: dict):
        self.colors = colors
        titlebar_bg = colors["titlebar_bg"]
        button_bg = colors["button_bg"]
        sidebar_bg = colors["sidebar_bg"]
        workspace_bg = colors["workspace_bg"]
        text_color = colors["text_color"]

        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {workspace_bg}; }}
            QMenuBar {{
                background-color: {titlebar_bg}; color: {text_color}; border: none;
            }}
            QMenuBar::item:selected {{ background-color: {button_bg}; }}
            QMenu {{
                background-color: {sidebar_bg}; color: {text_color}; border: 1px solid #454545;
            }}
            QMenu::item:selected {{ background-color: {button_bg}; }}
            QTabWidget::pane {{ border: none; background-color: {workspace_bg}; }}
            QTabBar::tab {{
                background-color: {sidebar_bg}; color: {text_color};
                padding: 6px 14px; border: none; margin-right: 1px;
            }}
            QTabBar::tab:selected {{
                background-color: {workspace_bg}; color: {text_color};
                border-top: 2px solid #007acc;
            }}
            QSplitter::handle {{ background-color: {sidebar_bg}; }}
        """)

        # propagar a los sub-widgets
        self.explorer.apply_colors({
            "sidebar_bg": sidebar_bg,
            "button_bg": button_bg,
            "text_color": text_color,
        })
        for i in range(self.tabs.count()):
            editor = self.tabs.widget(i)
            if isinstance(editor, CodeEditor):
                editor.apply_colors(workspace_bg, text_color)

        self.run_button.setStyleSheet(f"""
            QToolButton {{ border: none; border-radius: 4px; margin-right: 4px; }}
            QToolButton:hover {{ background-color: {button_bg}; }}
        """)

    def _open_color_dialog(self):
        dialog = ColorSettingsDialog(self.colors, self)
        dialog.colorsPreview.connect(self.apply_theme)  # previsualización en vivo
        if dialog.exec() == QDialog.DialogCode.Accepted:
            final_colors = dialog.result_colors()
            self.apply_theme(final_colors)
            self.settings.set_colors(final_colors)
        else:
            # canceló: restaurar el tema que había antes de abrir el diálogo
            self.apply_theme(self.settings.get_colors())

    # ------------------------------------------------------------------ #
    # persistencia de la última carpeta abierta

    def _restore_last_folder(self):
        last_folder = self.settings.get_last_folder()
        if last_folder and os.path.isdir(last_folder):
            self.explorer.open_folder(last_folder)

    def closeEvent(self, event):
        current_folder = self.explorer.current_root_folder()
        self.settings.set_last_folder(current_folder)
        self.settings.sync()
        super().closeEvent(event)

    # ------------------------------------------------------------------ #
    # manejo de pestañas / archivos

    def open_file(self, path: str):
        if not path.endswith(".java"):
            QMessageBox.warning(self, "Archivo no válido", "Solo se admiten archivos .java")
            return

        if path in self._open_tabs:
            self.tabs.setCurrentIndex(self._open_tabs[path])
            return

        editor = CodeEditor()
        editor.apply_colors(self.colors["workspace_bg"], self.colors["text_color"])
        try:
            with open(path, "r", encoding="utf-8") as f:
                editor.setPlainText(f.read())
        except OSError as e:
            QMessageBox.critical(self, "Error al abrir", str(e))
            return

        editor.setProperty("file_path", path)
        filename = os.path.basename(path)
        index = self.tabs.addTab(editor, filename)
        self.tabs.setCurrentIndex(index)
        self._open_tabs[path] = index

    def _close_tab(self, index: int):
        widget = self.tabs.widget(index)
        path = widget.property("file_path") if widget else None
        self.tabs.removeTab(index)
        if path in self._open_tabs:
            del self._open_tabs[path]
        # reindexar rutas de pestañas restantes
        for p, i in list(self._open_tabs.items()):
            if i > index:
                self._open_tabs[p] = i - 1

    def _current_editor(self) -> CodeEditor | None:
        return self.tabs.currentWidget()

    def save_current_file(self):
        editor = self._current_editor()
        if editor is None:
            return
        path = editor.property("file_path")
        if not path:
            self.save_current_file_as()
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(editor.toPlainText())

    def save_current_file_as(self):
        editor = self._current_editor()
        if editor is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Guardar como", "", "Java Files (*.java)")
        if path:
            if not path.endswith(".java"):
                path += ".java"
            with open(path, "w", encoding="utf-8") as f:
                f.write(editor.toPlainText())
            editor.setProperty("file_path", path)
            index = self.tabs.currentIndex()
            self.tabs.setTabText(index, os.path.basename(path))
            self._open_tabs[path] = index

    def _toggle_explorer(self):
        self.explorer.setVisible(not self.explorer.isVisible())
        
    def _show_credits(self):
        credits_dialog = credits_window(self)
        credits_dialog.exec()