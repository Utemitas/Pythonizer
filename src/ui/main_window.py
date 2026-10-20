import os
import tempfile
from PyQt6.QtWidgets import (
    QMainWindow, QSplitter, QTabWidget, QToolButton,
    QFileDialog, QMessageBox, QDialog
)
from PyQt6.QtCore import Qt, QSize, QPoint
from PyQt6.QtGui import QAction, QKeySequence, QIcon, QPixmap, QPainter, QPolygon, QColor

from ui.explorer_panel import ExplorerPanel
from ui.editor_widget import CodeEditor
from ui.settings import AppSettings, with_defaults, rgba
from ui.color_settings_dialog import ColorSettingsDialog
from ui.credits_window import credits_window
from anaLEX.motor.lexer import Lexer
from ui.show_tables import LexerWindow
from ui.gramatica_window import GramaticaWindow
from ui.palette_panel import PalettePanel
from ui.coleccion_window import ColeccionWindow
from ui.tabla_analisis_window import TablaAnalisisWindow
from anaSIN.Coleccion_Canonica.coleccioncanonica import ColeccionCanonica
from anaSIN.Tabla_Analisis.tabla_analisis import TablaAnalisis
from anaSIN.gramatica import Gramatica
from anaSIN.primeros_siguientes.primeros import Primeros
from anaSIN.primeros_siguientes.siguientes import Siguientes


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Pythonizer — Java to Python Transpiler")
        self.resize(1300, 850)

        self._open_tabs: dict[str, int] = {}  # path -> tab index
        self._results_window: LexerWindow | GramaticaWindow | None = None
        self.settings = AppSettings()
        self.colors = self.settings.get_colors()
        self.lexer = Lexer()

        self._build_ui()
        self.palette = PalettePanel(self)  # panel flotante para gramáticas (F5 sobre .txt)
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
        
        
        # --- Run ---
        run_menu = menubar.addMenu("Run")
        self.act_run = QAction("Transpile / Analyze", self)
        self.act_run.setShortcut(QKeySequence("F5"))
        self.act_run.triggered.connect(self._on_run_clicked)
        run_menu.addAction(self.act_run)

        # --- Credits ---
        credits_menu = menubar.addMenu("Credits")
        self.act_credits = QAction("Show credits", self)
        self.act_credits.triggered.connect(self._show_credits)
        credits_menu.addAction(self.act_credits)

    # ------------------------------------------------------------------ #
    # botón "play" (transpilar) en la esquina superior derecha

    def _build_run_button(self):
        self.run_button = QToolButton()
        self.run_button.setToolTip("Transpile (Java → Python)  —  F5")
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
            QMessageBox.information(self, "Sin archivo", "Abre un archivo .java o .txt primero.")
            return

        # Si ya hay una ventana de resultados abierta, se cierra y se vuelve a
        # generar con el contenido actual del editor (así F5 siempre "re-corre").
        if self._results_window is not None:
            self._results_window.close()
            self._results_window = None

        path = editor.property("file_path") or ""
        if path.lower().endswith(".txt"):
            # Las gramáticas no abren ventana: se muestra el panel flotante.
            self._run_grammar(editor.toPlainText())
            return

        try:
            window = self._build_lexer_window(editor.toPlainText())
        except Exception as e:  # que un error del análisis no tumbe la aplicación
            QMessageBox.critical(self, "Error al analizar", f"{type(e).__name__}: {e}")
            return

        if window is None:  # hubo error y ya se avisó al usuario
            return
        self._results_window = window
        window.show()
        window.raise_()
        window.activateWindow()

    def _build_lexer_window(self, code: str) -> LexerWindow:
        self.lexer._reiniciar()
        self.lexer.lexerFuente(code)
        return LexerWindow(None, self.lexer.reporte())

    def _run_grammar(self, text: str) -> None:
        """F5 sobre un .txt: abre el panel flotante para elegir qué mostrar.
        La gramática se carga del texto del editor (incluye cambios sin guardar)
        solo cuando se elige una opción.

        Para agregar otro análisis basta con añadir una entrada aquí."""
        self.palette.open_menu({
            "Primeros y Siguientes": lambda: self._show_primeros_siguientes(text),
            "Colección canónica": lambda: self._show_coleccion_canonica(text),
            "Tabla de análisis sintáctico": lambda: self._show_tabla_analisis(text),
        })

    def _cargar_gramatica(self, text: str) -> "Gramatica | None":
        """Gramatica solo sabe leer desde un archivo, así que se usa uno temporal.
        Si hay error avisa al usuario y devuelve None."""
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", suffix=".txt", delete=False, encoding="utf-8"
            ) as tmp:
                tmp.write(text)
                tmp_path = tmp.name

            gramatica = Gramatica()
            gramatica.cargar_desde_txt(tmp_path)
            return gramatica
        except (ValueError, OSError) as e:
            QMessageBox.warning(self, "Gramática inválida", str(e))
        except Exception as e:
            QMessageBox.critical(
                self, "Error al procesar la gramática", f"{type(e).__name__}: {e}"
            )
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)
        return None

    def _mostrar_resultado(self, window) -> None:
        if self._results_window is not None:
            self._results_window.close()
        self._results_window = window
        window.show()
        window.raise_()
        window.activateWindow()

    def _show_primeros_siguientes(self, text: str) -> None:
        gramatica = self._cargar_gramatica(text)
        if gramatica is None:
            return
        try:
            primeros = Primeros(gramatica)
            primeros_res = primeros.calcular()
            siguientes_res = Siguientes(gramatica, primeros).calcular()
        except Exception as e:
            QMessageBox.critical(
                self, "Error al calcular Primeros y Siguientes",
                f"{type(e).__name__}: {e}",
            )
            return

        # no_terminales es un set (sin orden): se muestran en el orden en que
        # aparecen como lado izquierdo en el archivo; los que no tengan
        # producciones van al final.
        orden = []
        for prod in gramatica.producciones:
            if prod.izquierda not in orden:
                orden.append(prod.izquierda)
        orden += sorted(gramatica.no_terminales - set(orden))

        self._mostrar_resultado(
            GramaticaWindow(None, primeros_res, siguientes_res, orden)
        )

    def _show_coleccion_canonica(self, text: str) -> None:
        gramatica = self._cargar_gramatica(text)
        if gramatica is None:
            return

        # La colección canónica parte de la producción aumentada S' -> S $
        if hasattr(gramatica, "es_aumentada") and not gramatica.es_aumentada():
            QMessageBox.warning(
                self, "Gramática no aumentada",
                "La colección canónica necesita una gramática aumentada: "
                "la primera producción debe ser de la forma S' → S $.",
            )
            return

        try:
            coleccion = ColeccionCanonica(gramatica).construir()
        except Exception as e:
            QMessageBox.critical(
                self, "Error al construir la colección canónica",
                f"{type(e).__name__}: {e}",
            )
            return

        self._mostrar_resultado(ColeccionWindow(None, coleccion))

    def _show_tabla_analisis(self, text: str) -> None:
        gramatica = self._cargar_gramatica(text)
        if gramatica is None:
            return

        if not gramatica.es_aumentada():
            QMessageBox.warning(
                self, "Gramática no aumentada",
                "La tabla de análisis necesita una gramática aumentada: "
                "la primera producción debe ser de la forma S' → S $.",
            )
            return

        try:
            primeros = Primeros(gramatica)
            primeros.calcular()
            siguientes = Siguientes(gramatica, primeros)
            siguientes.calcular()
            coleccion = ColeccionCanonica(gramatica).construir()
            tabla = TablaAnalisis(gramatica, coleccion, siguientes).construir()
        except Exception as e:
            QMessageBox.critical(
                self, "Error al construir la tabla de análisis",
                f"{type(e).__name__}: {e}",
            )
            return

        self._mostrar_resultado(TablaAnalisisWindow(None, tabla))

    # ------------------------------------------------------------------ #
    # tema / colores

    def apply_theme(self, colors: dict):
        colors = with_defaults(colors)
        self.colors = colors
        titlebar_bg = colors["titlebar_bg"]
        button_bg = colors["button_bg"]
        sidebar_bg = colors["sidebar_bg"]
        workspace_bg = colors["workspace_bg"]
        text_color = colors["text_color"]
        selection_bg = colors["selection_bg"]
        border = rgba(text_color, 0.25)

        self.setStyleSheet(f"""
            QMainWindow {{ background-color: {workspace_bg}; }}
            QMenuBar {{
                background-color: {titlebar_bg}; color: {text_color}; border: none;
            }}
            QMenuBar::item:selected {{ background-color: {button_bg}; }}
            QMenu {{
                background-color: {sidebar_bg}; color: {text_color}; border: 1px solid {border};
            }}
            QMenu::item:selected {{ background-color: {button_bg}; }}
            QTabWidget::pane {{ border: none; background-color: {workspace_bg}; }}
            QTabBar::tab {{
                background-color: {sidebar_bg}; color: {text_color};
                padding: 6px 14px; border: none; margin-right: 1px;
            }}
            QTabBar::tab:hover {{ background-color: {button_bg}; }}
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
            "selection_bg": selection_bg,
        })
        for i in range(self.tabs.count()):
            editor = self.tabs.widget(i)
            if isinstance(editor, CodeEditor):
                editor.apply_colors(workspace_bg, text_color, selection_bg)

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
        if not path.lower().endswith((".java", ".txt")):
            QMessageBox.warning(self, "Archivo no válido", "Solo se admiten archivos .java y .txt")
            return

        if path in self._open_tabs:
            self.tabs.setCurrentIndex(self._open_tabs[path])
            return

        editor = CodeEditor()
        editor.apply_colors(
            self.colors["workspace_bg"], self.colors["text_color"], self.colors["selection_bg"]
        )
        if path.lower().endswith(".txt"):
            editor.highlighter.setDocument(None)  # sin resaltado de Java en gramáticas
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
        path, selected = QFileDialog.getSaveFileName(
            self, "Guardar como", "", "Java Files (*.java);;Text Files (*.txt)"
        )
        if path:
            if not path.lower().endswith((".java", ".txt")):
                path += ".txt" if "*.txt" in selected else ".java"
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