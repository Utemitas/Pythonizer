import base64
import os
import sys
import tempfile
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QSplitter, QTabWidget, QToolButton,
    QFileDialog, QMessageBox, QDialog, QLabel
)
from PyQt6.QtCore import (
    Qt, QByteArray, QSize, QPoint, QPointF, QRectF, qInstallMessageHandler
)
from PyQt6.QtGui import (
    QAction, QActionGroup, QKeySequence, QIcon, QPixmap, QPainter, QPolygon, QColor, QPen, QFont
)

from ui.explorer_panel import ExplorerPanel, icono_para_archivo
from ui import escala
from ui.editor_widget import CodeEditor, Diagnostico
from ui.logo import python_logo_path, LOGO_SIZE
from ui.settings import (
    AppSettings, with_defaults, rgba, tint, is_dark, border_for, controls_qss,
    scrollbar_qss, ACCENT, MUTED_TEXT,
)
from ui.color_settings_dialog import ColorSettingsDialog
from ui.credits_window import credits_window
from anaLEX.motor.lexer import Lexer
from ui.show_tables import LexerWindow
from ui.gramatica_window import GramaticaWindow
from ui.palette_panel import PalettePanel
from ui.coleccion_window import ColeccionWindow
from ui.tabla_analisis_window import TablaAnalisisWindow
from ui.analisis_sintactico_window import AnalisisSintacticoWindow
from ui.analizador_sintactico_final_window import AnalizadorSintacticoFinalWindow
from ui.flex_bison_window import FlexWindow, BisonWindow, diagnosticos
from ui.results_window import ResultsWindow
from anaFlexBison.ejecutor import (
    RESULTADOS_FLEXBISON_DIR,
    analizar as analizar_flex_bison,
    analizar_semantico_bison,
    compilar_fuentes,
    ErrorFlexBison,
)
from anaSINanaSEM.Coleccion_Canonica.coleccioncanonica import ColeccionCanonica
from anaSINanaSEM.Tabla_Analisis.tabla_analisis import TablaAnalisis
from anaSINanaSEM.gramatica import Gramatica
from anaSINanaSEM.primeros_siguientes.primeros import Primeros
from anaSINanaSEM.primeros_siguientes.siguientes import Siguientes
from anaSINanaSEM.anaSinLR import AnaSinLR
from anaSINanaSEM.anaSem import AnaSemLR, ErrorAccionSemantica, TablaAcciones
from ui.analizador_semantico_window import AnalizadorSemanticoWindow
from ui.analizador_semantico_final_window import AnalizadorSemanticoFinalWindow
from ui.semantico_bison_window import SemanticoBisonWindow
from ui.entradas_dialog import EntradasDialog
from ui.fases import ANALIZADOR_DIR, FASES, TESTS_DIR, Algoritmo, Fase
from proyecto.proyecto import Proyecto, escribir as escribir_proyecto
from proyecto.traductores import TraductorBison, TraductorLR, nombre_bison, nombre_lr
from ui.transpilador import CARPETA_TRANSPILADOR, MOTORES, VistaTranspilador

RESULTADOS_COMPILADOR_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__), "..", "..", "Resultados", "Resultados_Compilador"
    )
)

_qt_message_handler_anterior = None
_qt_message_handler_instalado = False


def _filtrar_aviso_grab_mouse(tipo, contexto, mensaje):
    if "This plugin supports grabbing the mouse only for popup windows" in str(mensaje):
        return
    if _qt_message_handler_anterior is not None:
        _qt_message_handler_anterior(tipo, contexto, mensaje)
    else:
        sys.stderr.write(f"{mensaje}\n")


def _icono_cerrar(color: str) -> QIcon:
    """La "x" fina de las pestañas de VS Code."""
    pix = QPixmap(32, 32)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 2.4)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.drawLine(QPointF(10, 10), QPointF(22, 22))
    p.drawLine(QPointF(22, 10), QPointF(10, 22))
    p.end()
    return QIcon(pix)


class EditorTabs(QTabWidget):
    """Pestañas del editor. Sin archivos abiertos muestra, como VS Code, el
    logo en marca de agua y los atajos principales."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hints: list[QAction] = []
        self._text = QColor("#3b3b3b")
        self._logo = python_logo_path()

    def set_watermark(self, actions: list[QAction], text_color: str):
        self._hints = actions
        self._text = QColor(text_color)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.count():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2 - escala.px(40)

        # logo en marca de agua
        size = min(180.0 * escala.factor(), self.width() * 0.3, self.height() * 0.3)
        p.save()
        p.translate(cx - size / 2, cy - size - escala.px(10))
        p.scale(size / LOGO_SIZE, size / LOGO_SIZE)
        marca = QColor(self._text)
        marca.setAlpha(18)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(marca)
        p.drawPath(self._logo)
        p.restore()

        # atajos: etiqueta a la izquierda, teclas en "teclitas" a la derecha
        px = escala.px
        label_font = QFont()
        label_font.setPixelSize(px(13))
        key_font = QFont()
        key_font.setPixelSize(px(11))
        muted = QColor(self._text)
        muted.setAlpha(150)
        y = cy + px(20)
        for action in self._hints:
            if action.shortcut().isEmpty():
                continue
            label = action.text().replace("…", "").replace("&", "")
            p.setFont(label_font)
            p.setPen(muted)
            p.drawText(QRectF(0, y, cx - px(8), px(24)),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, label)
            x = cx + px(8)
            p.setFont(key_font)
            fm = p.fontMetrics()
            for chord in action.shortcut().toString(QKeySequence.SequenceFormat.NativeText).split(", "):
                for key in chord.split("+"):
                    w = fm.horizontalAdvance(key) + px(10)
                    box = QRectF(x, y + px(3), w, px(18))
                    p.setPen(QPen(QColor(0, 0, 0, 40), 1))
                    p.setBrush(QColor(221, 221, 221, 100))
                    p.drawRoundedRect(box.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
                    p.setPen(muted)
                    p.drawText(box, Qt.AlignmentFlag.AlignCenter, key)
                    x += w + px(3)
                x += px(6)
            y += px(30)
        p.end()


class MainWindow(VistaTranspilador, QMainWindow):
    def __init__(self):
        global _qt_message_handler_anterior, _qt_message_handler_instalado
        if not _qt_message_handler_instalado:
            _qt_message_handler_anterior = qInstallMessageHandler(
                _filtrar_aviso_grab_mouse
            )
            _qt_message_handler_instalado = True
        super().__init__()
        self.setWindowTitle("Pythonizer — Java to Python Transpiler")
        self.resize(1300, 850)       # la ventana no crece con el zoom: su contenido sí

        self._results_window: ResultsWindow | None = None
        self._dialogo_entradas: EntradasDialog | None = None
        self._algoritmo_seleccionado: tuple[Fase, Algoritmo] | None = None
        self._motor_transpilador: str | None = None  # "lr" / "bison" en modo transpilador
        self.settings = AppSettings()
        self.colors = self.settings.get_colors()
        self.lexer = Lexer()
        escala.instalar()
        escala.fijar(self.settings.get_zoom(), guardar=False)

        self._build_ui()
        self._crear_panel_salida()
        self.palette = PalettePanel(self)  # panel flotante de F5: qué análisis correr
        self._build_menus()
        self._build_run_button()
        self.apply_theme(self.colors)
        self._restore_last_folder()
        self._restaurar_sesion()
        escala.avisos.cambiada.connect(self._al_cambiar_zoom)

    # ------------------------------------------------------------------ #
    # construcción de UI

    def _build_ui(self):
        self.explorer = ExplorerPanel()
        self.explorer.fileOpened.connect(self.open_file)

        self.tabs = EditorTabs()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        escala.seguir(self.tabs, lambda: self.tabs.setIconSize(QSize(escala.px(16), escala.px(16))))
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setElideMode(Qt.TextElideMode.ElideNone)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(lambda _: self._update_status_bar())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.explorer)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([escala.px(260), max(200, 1300 - escala.px(260))])
        splitter.setHandleWidth(1)

        self.setCentralWidget(splitter)
        self._splitter = splitter

        # barra de estado (solo informativa): posición del cursor, codificación, lenguaje
        status = self.statusBar()
        status.setSizeGripEnabled(False)
        self.status_cursor = QLabel()
        self.status_encoding = QLabel("UTF-8")
        self.status_eol = QLabel("LF")
        self.status_language = QLabel()
        self.status_zoom = QLabel()
        for label in (self.status_cursor, self.status_zoom, self.status_encoding,
                      self.status_eol, self.status_language):
            status.addPermanentWidget(label)
        self._update_status_bar()

    def _build_menus(self):
        menubar = self.menuBar()

        # --- File ---
        file_menu = menubar.addMenu("File")

        act_open_folder = QAction("Open Folder…", self)
        act_open_folder.setShortcut(QKeySequence("Ctrl+K, Ctrl+O"))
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

        self._act_open_folder = act_open_folder
        self._act_open_file = act_open_file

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

        # "Ctrl+=" cubre el teclado inglés, donde "+" va con Shift
        for texto, atajos, slot in (
            ("Zoom In", ("Ctrl++", "Ctrl+="), lambda: escala.cambiar(1)),
            ("Zoom Out", ("Ctrl+-",), lambda: escala.cambiar(-1)),
            ("Reset Zoom", ("Ctrl+0",), lambda: escala.fijar(1.0)),
        ):
            accion = QAction(texto, self)
            accion.setShortcuts([QKeySequence(a) for a in atajos])
            # también con el foco en una ventana de resultados
            accion.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
            accion.triggered.connect(lambda _, s=slot: s())
            view_menu.addAction(accion)

        view_menu.addSeparator()

        act_colors = QAction("Colors…", self)
        act_colors.triggered.connect(self._open_color_dialog)
        view_menu.addAction(act_colors)
        
        
        # --- Fases del compilador: un menú por fase con sus algoritmos ---
        self.act_run = QAction("Analizar…", self)
        self.act_run.setShortcut(QKeySequence("F5"))
        self.act_run.triggered.connect(self._on_run_clicked)
        self.addAction(self.act_run)  # F5 funciona aunque no esté en un menú

        for fase in FASES:
            menu = menubar.addMenu(fase.nombre)
            menu.setToolTipsVisible(True)
            for algoritmo in fase.algoritmos:
                accion = QAction(f"{algoritmo.nombre}…", self)
                accion.setToolTip(algoritmo.descripcion)
                accion.triggered.connect(
                    lambda _, f=fase, a=algoritmo: self._seleccionar_algoritmo(f, a))
                menu.addAction(accion)

        # --- Transpilador: Java → Python, revisando antes de guardar ---
        menu = menubar.addMenu("Transpilador")
        grupo = QActionGroup(self)
        self._acciones_motor = {}
        for motor, (nombre, _, _) in MOTORES.items():
            accion = QAction(f"Abrir con {nombre}", self)
            accion.setCheckable(True)
            accion.triggered.connect(lambda _, m=motor: self._seleccionar_transpilador(m))
            grupo.addAction(accion)
            menu.addAction(accion)
            self._acciones_motor[motor] = accion
        self._grupo_motor = grupo
        menu.addSeparator()
        self.act_transpilar = QAction("Transpilar archivo actual", self)
        self.act_transpilar.triggered.connect(
            lambda: self.transpilar_actual(self._motor_transpilador or "lr"))
        menu.addAction(self.act_transpilar)
        self.act_guardar_traduccion = QAction("Guardar traducción…", self)
        self.act_guardar_traduccion.triggered.connect(lambda: self.guardar_traduccion())
        menu.addAction(self.act_guardar_traduccion)
        self.act_descartar_traduccion = QAction("Descartar traducción", self)
        self.act_descartar_traduccion.triggered.connect(lambda: self.descartar_traduccion())
        menu.addAction(self.act_descartar_traduccion)
        self._al_cambiar_traduccion()

        # --- Credits ---
        credits_menu = menubar.addMenu("Credits")
        self.act_credits = QAction("Show credits", self)
        self.act_credits.triggered.connect(self._show_credits)
        credits_menu.addAction(self.act_credits)
        
        # atajos que se muestran en el editor vacío
        self.tabs.set_watermark([
            self._act_open_folder, self._act_open_file, self.act_toggle_explorer, self.act_run,
        ], self.colors["text_color"])

    # ------------------------------------------------------------------ #
    # botón "play" (transpilar) en la esquina superior derecha

    def _build_run_button(self):
        self.run_button = QToolButton()
        self.run_button.setToolTip("Analizar: elegir fase y algoritmo  —  F5")
        self.run_button.setAutoRaise(True)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.run_button.clicked.connect(self._on_run_clicked)
        self.menuBar().setCornerWidget(self.run_button, Qt.Corner.TopRightCorner)

        def medidas():
            self.run_button.setIconSize(QSize(escala.px(16), escala.px(16)))
            self.run_button.setFixedSize(escala.px(30), escala.px(26))
            self._update_run_icon("#388a34")  # verde del botón "Run" de VS Code
            # el menú no recalcula solo el hueco de su esquina
            self.menuBar().setCornerWidget(self.run_button, Qt.Corner.TopRightCorner)
            self.run_button.show()

        escala.seguir(self.run_button, medidas)

    def _update_run_icon(self, color_hex: str):
        size = 16
        pix = QPixmap(escala.px(size), escala.px(size))
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(pix.width() / size, pix.height() / size)
        painter.setBrush(QColor(color_hex))
        painter.setPen(Qt.PenStyle.NoPen)
        triangle = QPolygon([QPoint(3, 1), QPoint(3, size - 1), QPoint(size - 1, size // 2)])
        painter.drawPolygon(triangle)
        painter.end()
        self.run_button.setIcon(QIcon(pix))

    # ------------------------------------------------------------------ #
    # fases → algoritmo → entradas → ejecución

    def _on_run_clicked(self):
        """Inicia el algoritmo seleccionado o permite elegir uno para la próxima vez."""
        if self._motor_transpilador is not None:
            self.transpilar_actual(self._motor_transpilador)
            return
        if self._algoritmo_seleccionado is not None:
            self._ejecutar_algoritmo(*self._algoritmo_seleccionado)
            return
        opciones = {fase.titulo: (lambda f=fase: self._elegir_algoritmo(f)) for fase in FASES}
        for motor, (nombre, _, _) in MOTORES.items():
            opciones[f"Transpilador · {nombre}"] = (
                lambda m=motor: self._seleccionar_transpilador(m))
        self.palette.open_menu(opciones, placeholder="Elige la fase del compilador…")

    def _elegir_algoritmo(self, fase: Fase) -> None:
        self.palette.open_menu(
            {a.nombre: (lambda a=a: self._seleccionar_algoritmo(fase, a))
             for a in fase.algoritmos},
            placeholder=f"{fase.nombre}: elige el algoritmo…",
        )

    def _seleccionar_algoritmo(self, fase: Fase, algoritmo: Algoritmo) -> None:
        """Selecciona la tarea y muestra su carpeta de pruebas sin iniciarla."""
        seleccion = (fase, algoritmo)
        if seleccion != self._algoritmo_seleccionado:
            if not self._cerrar_archivos_abiertos():
                return
        self._algoritmo_seleccionado = (fase, algoritmo)
        self._marcar_motor(None)
        carpeta = ANALIZADOR_DIR if algoritmo.compilacion else algoritmo.carpeta_abs
        if not os.path.isdir(carpeta):
            carpeta = TESTS_DIR
        self.explorer.open_folder(carpeta)
        self.explorer.show()
        self.run_button.setToolTip(f"Iniciar {algoritmo.nombre}  —  F5")

    def _seleccionar_transpilador(self, motor: str) -> None:
        """Abre tests/transpilador; desde ahí F5 transpila el .java abierto."""
        if self._motor_transpilador is None:
            if not self._cerrar_archivos_abiertos():
                self._marcar_motor(None)
                return
            os.makedirs(CARPETA_TRANSPILADOR, exist_ok=True)
            self.explorer.open_folder(CARPETA_TRANSPILADOR)
        self._algoritmo_seleccionado = None
        self._marcar_motor(motor)
        self.explorer.show()

    def _marcar_motor(self, motor: "str | None") -> None:
        """Entra (o sale, con None) del modo transpilador."""
        self._motor_transpilador = motor
        self.explorer.model.mostrar_python(motor is not None)
        self._grupo_motor.setExclusive(False)
        for clave, accion in self._acciones_motor.items():
            accion.setChecked(clave == motor)
        self._grupo_motor.setExclusive(True)
        if motor is not None:
            self.run_button.setToolTip(f"Transpilar con {MOTORES[motor][0]}  —  F5")

    def _al_cambiar_traduccion(self) -> None:
        hay = self._traduccion is not None
        if hasattr(self, "act_guardar_traduccion"):
            self.act_guardar_traduccion.setEnabled(hay)
            self.act_descartar_traduccion.setEnabled(hay)

    def _ejecutar_algoritmo(self, fase: Fase, algoritmo: Algoritmo) -> None:
        """Pide las entradas del algoritmo (de su carpeta de pruebas) y lo ejecuta."""
        editor = self._current_editor()
        actual = editor.property("file_path") if editor is not None else None
        abiertas = [self.tabs.widget(i).property("file_path") or ""
                    for i in range(self.tabs.count())]
        dialogo = EntradasDialog(
            self, fase, algoritmo, abiertas=abiertas, actual=actual,
            abrir_archivo=self.open_file,
            compilar_archivos=self._compilar_entradas,
        )
        if not algoritmo.compilacion:
            self.explorer.open_folder(dialogo.carpeta)
        self.explorer.show()
        if algoritmo.compilacion:
            dialogo.setModal(False)
            dialogo.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            self._dialogo_entradas = dialogo
            dialogo.accepted.connect(
                lambda f=fase, a=algoritmo, d=dialogo:
                    self._ejecutar_con_entradas(f, a, d)
            )
            dialogo.finished.connect(
                lambda _resultado, d=dialogo:
                    self._limpiar_dialogo_entradas(d)
            )
            dialogo.show()
            dialogo.raise_()
            dialogo.activateWindow()
            return

        if dialogo.exec() != QDialog.DialogCode.Accepted:
            return
        self._ejecutar_con_entradas(fase, algoritmo, dialogo)

    def _limpiar_dialogo_entradas(self, dialogo: EntradasDialog) -> None:
        if self._dialogo_entradas is dialogo:
            self._dialogo_entradas = None

    def _ejecutar_con_entradas(
        self, fase: Fase, algoritmo: Algoritmo, dialogo: EntradasDialog
    ) -> None:
        rutas = dialogo.rutas()

        if self._results_window is not None:
            self._results_window.close()
            self._results_window = None

        ejecutores = {
            "lexico_afd": lambda: self._show_lexer(rutas["programa"]),
            "lexico_flex": lambda: self._show_flex_bison(
                rutas["programa"], FlexWindow, rutas["ejecutable"]),
            "primeros_siguientes": lambda: self._show_primeros_siguientes(
                self._leer_o_avisar(rutas["gramatica"])),
            "coleccion_canonica": lambda: self._show_coleccion_canonica(
                self._leer_o_avisar(rutas["gramatica"])),
            "tabla_analisis": lambda: self._show_tabla_analisis(
                self._leer_o_avisar(rutas["gramatica"])),
            "sintactico_lr": lambda: self._show_analisis_sintactico(
                rutas["gramatica"], rutas["programa"]),
            "sintactico_bison": lambda: self._show_flex_bison(
                rutas["programa"], BisonWindow, rutas["ejecutable"]),
            "sintactico_final": lambda: self._show_analizador_sintactico_final(
                rutas["programa"]),
            "semantico": lambda: self._analisis_semantico(
                rutas["gramatica"], rutas["acciones"], rutas["programa"]),
            "semantico_final": lambda: self._show_analizador_semantico_final(
                rutas["programa"]),
            "semantico_bison": lambda: self._show_semantico_bison(
                rutas["programa"], rutas["ejecutable"]),
        }
        ejecutores[algoritmo.id]()

    def _compilar_entradas(self, algoritmo: Algoritmo, rutas: dict) -> str:
        try:
            lexer_codigo = self._leer_archivo(rutas["lexer"])
            parser_codigo = (
                self._leer_archivo(rutas["parser"]) if rutas.get("parser") else None
            )
        except OSError as error:
            raise ErrorFlexBison(f"No se pudo leer el archivo seleccionado: {error}") from error
        return compilar_fuentes(
            rutas["lexer"],
            rutas.get("parser"),
            algoritmo.compilacion,
            lexer_codigo=lexer_codigo,
            parser_codigo=parser_codigo,
        )

    def _leer_o_avisar(self, path: str) -> "str | None":
        try:
            return self._leer_archivo(path)
        except OSError as e:
            QMessageBox.warning(self, "No se pudo abrir el archivo", str(e))
            return None

    def _programa(self, path: str):
        """(código, nombre, pestaña) del programa fuente; el código sale de la
        pestaña si está abierta (con sus cambios sin guardar)."""
        code = self._leer_o_avisar(path)
        return code, os.path.basename(path), self._pestana_de(path)

    @staticmethod
    def _marcar_errores_lexicos(editor: "CodeEditor | None", errores) -> None:
        if editor is None:
            return
        editor.set_diagnostics(
            Diagnostico(e.linea, e.columna, f"{e.mensaje}: {e.lexema}", len(e.lexema))
            for e in errores
        )

    def _show_lexer(self, path: str) -> None:
        code, _, editor = self._programa(path)
        if code is None:
            return
        try:
            window = self._build_lexer_window(code)
        except Exception as e:  # que un error del análisis no tumbe la aplicación
            QMessageBox.critical(self, "Error al analizar", f"{type(e).__name__}: {e}")
            return
        self._marcar_errores_lexicos(editor, self.lexer.tablaErrores)
        self._mostrar_resultado(window)

    def _build_lexer_window(self, code: str) -> LexerWindow:
        self.lexer._reiniciar()
        self.lexer.lexerFuente(code)
        return LexerWindow(None, self.lexer.reporte())

    def _show_flex_bison(self, path: str, ventana, ejecutable: str = None) -> None:
        code, programa, editor = self._programa(path)
        if code is None:
            return
        try:
            resultado = analizar_flex_bison(
                code, solo_lexer=ventana is FlexWindow, ejecutable=ejecutable
            )
        except ErrorFlexBison as e:
            QMessageBox.critical(self, "Error con Flex/Bison", str(e))
            return
        except Exception as e:  # que un error del análisis no tumbe la aplicación
            QMessageBox.critical(self, "Error al analizar", f"{type(e).__name__}: {e}")
            return
        if editor is not None:
            editor.set_diagnostics(diagnosticos(resultado))
        self._mostrar_resultado(ventana(None, resultado, programa))

    def _show_analizador_sintactico_final(self, path: str) -> None:
        code, programa, editor = self._programa(path)
        if code is None:
            return
        ruta_gramatica = os.path.join(
            os.path.dirname(__file__), "..", "anaSINanaSEM", "Gramatica Java", "GramaticaJava.txt"
        )
        try:
            gramatica = Gramatica()
            gramatica.cargar_desde_txt(os.path.normpath(ruta_gramatica))
            lexer = Lexer()
            tokens = lexer.lexerFuente(Proyecto(path, self._leer_archivo).fuente_revision(path))
            self._marcar_errores_lexicos(editor, lexer.tablaErrores)

            primeros = Primeros(gramatica)
            primeros.calcular()
            siguientes = Siguientes(gramatica, primeros)
            siguientes.calcular()
            coleccion = ColeccionCanonica(gramatica).construir()
            tabla = TablaAnalisis(gramatica, coleccion, siguientes).construir()
        except Exception as e:
            QMessageBox.critical(
                self, "Error en el Analizador Sintáctico Final",
                f"{type(e).__name__}: {e}",
            )
            return

        analizador = None
        aceptada = False
        errores_sintacticos = []
        try:
            analizador = AnaSinLR(tokens, gramatica)
            aceptada = analizador.analizar(mostrar=False)
        except SyntaxError as e:
            linea, columna = self._linea_token_error(analizador)
            errores_sintacticos.append((linea, columna, str(e)))

        if errores_sintacticos or lexer.tablaErrores:
            aceptada = False
        self._marcar_error_sintactico_final(
            editor, errores_sintacticos, analizador, lexer.tablaErrores
        )
        self._mostrar_resultado(
            AnalizadorSintacticoFinalWindow(
                None,
                tokens=tokens,
                tabla=tabla,
                analizador=analizador,
                aceptada=aceptada,
                errores_lexicos=lexer.tablaErrores,
                errores_sintacticos=errores_sintacticos,
                programa=programa,
            )
        )

    def _show_semantico_bison(self, path: str, ejecutable: str = None) -> None:
        code, programa, editor = self._programa(path)
        if code is None:
            return
        proyecto = self._cargar_proyecto(path, nombre_bison)
        if proyecto is None:
            return
        try:
            resultado = analizar_semantico_bison(
                proyecto.fuente_revision(path), ejecutable=ejecutable, tipos=proyecto.tipos)
        except ErrorFlexBison as error:
            QMessageBox.critical(self, "Error con el analizador semántico Bison", str(error))
            return
        except Exception as error:
            QMessageBox.critical(
                self, "Error al analizar", f"{type(error).__name__}: {error}"
            )
            return

        if editor is not None:
            editor.set_diagnostics(
                Diagnostico(int(linea), int(columna), descripcion, 1)
                for _, linea, columna, descripcion in resultado.errores
            )

        ruta_resultado, mensaje = "", ""
        if resultado.aceptado and resultado.traduccion:
            ruta_resultado, python, mensaje, errores = self._generar_traduccion(
                proyecto, TraductorBison(ejecutable), RESULTADOS_FLEXBISON_DIR)
            if ruta_resultado:
                resultado.traduccion = python
            if errores:
                resultado.aceptado = False
                resultado.errores.extend(
                    ("Proyecto", str(e.linea), str(e.columna),
                     f"{os.path.basename(e.ruta)}: {e.mensaje}") for e in errores)

        self._mostrar_resultado(
            SemanticoBisonWindow(
                None,
                resultado,
                programa,
                ruta_resultado,
                colors=self.colors,
                mensaje_resultado=mensaje,
            )
        )

    def _show_analizador_semantico_final(self, path: str) -> None:
        """Analiza un archivo Java usando la gramática y las acciones Java fijas."""
        code, programa, editor = self._programa(path)
        if code is None:
            return
        carpeta = os.path.normpath(os.path.join(
            os.path.dirname(__file__),
            "..",
            "anaSINanaSEM",
            "Gramatica Java",
        ))
        ruta_gramatica = os.path.join(carpeta, "GramaticaJava.txt")
        ruta_acciones = os.path.join(carpeta, "AccionesJava.txt")

        try:
            textos = {
                "gramatica": self._leer_archivo(ruta_gramatica),
                "acciones": self._leer_archivo(ruta_acciones),
                "programa": code,
            }
        except OSError as error:
            QMessageBox.warning(
                self,
                "No se pudo cargar el análisis semántico",
                str(error),
            )
            return

        gramatica = self._cargar_gramatica(textos["gramatica"])
        if gramatica is None:
            return

        try:
            acciones = TablaAcciones(gramatica).cargar_desde_texto(textos["acciones"])
        except ErrorAccionSemantica as error:
            QMessageBox.warning(
                self,
                "Acciones semánticas Java inválidas",
                str(error),
            )
            return

        proyecto = self._cargar_proyecto(path, nombre_lr)
        if proyecto is None:
            return
        lexer = Lexer()
        tokens = lexer.lexerFuente(proyecto.fuente_revision(path))
        self._marcar_errores_lexicos(editor, lexer.tablaErrores)

        try:
            analizador = AnaSemLR(tokens, gramatica, acciones)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Error al preparar el análisis semántico",
                f"{type(error).__name__}: {error}",
            )
            return

        aceptada = False
        errores_sintacticos = []
        try:
            aceptada = analizador.analizar(mostrar=False)
        except SyntaxError as error:
            linea, columna = self._linea_token_error(analizador)
            errores_sintacticos.append((linea, columna, str(error)))
        except Exception as error:
            QMessageBox.critical(
                self,
                "Error en el análisis semántico",
                f"{type(error).__name__}: {error}",
            )
            return

        self._marcar_error_sintactico_final(
            editor,
            errores_sintacticos,
            analizador,
            lexer.tablaErrores,
        )

        python, errores_proyecto, mensaje_resultado = None, [], ""
        correcto = aceptada and not errores_sintacticos and not lexer.tablaErrores
        if not correcto:
            mensaje_resultado = (
                "EL RESULTADO NO SE GUARDÓ PORQUE EL PROGRAMA TIENE "
                "ERRORES LÉXICOS O SINTÁCTICOS."
            )
        elif not isinstance(analizador.traduccion, str):
            mensaje_resultado = "EL ANALIZADOR NO GENERÓ UNA TRADUCCIÓN PARA GUARDAR."
        else:
            _, python, mensaje_resultado, errores_proyecto = self._generar_traduccion(
                proyecto, TraductorLR(), RESULTADOS_COMPILADOR_DIR)
            if errores_proyecto:
                aceptada = False
                errores_sintacticos = [(e.linea, e.columna, str(e)) for e in errores_proyecto]

        nombres = {
            "gramatica": os.path.basename(ruta_gramatica),
            "acciones": os.path.basename(ruta_acciones),
            "programa": programa,
        }
        self._mostrar_resultado(
            AnalizadorSemanticoFinalWindow(
                None,
                analizador=analizador,
                tabla=analizador.tablaAS,
                tokens=tokens,
                textos=textos,
                nombres=nombres,
                aceptada=aceptada and not lexer.tablaErrores,
                errores_lexicos=lexer.tablaErrores,
                errores_sintacticos=errores_sintacticos,
                colors=getattr(self, "colors", None),
                mensaje_resultado=mensaje_resultado,
                traduccion=python,
            )
        )

    def _cargar_proyecto(self, path: str, normalizar) -> "Proyecto | None":
        """El archivo junto con las clases de otros archivos que utiliza."""
        try:
            return Proyecto(path, self._leer_archivo, normalizar)
        except Exception as error:  # que un error del análisis no tumbe la aplicación
            QMessageBox.critical(
                self, "No se pudo leer el proyecto", f"{type(error).__name__}: {error}")
            return None

    def _generar_traduccion(self, proyecto: Proyecto, traductor, destino: str):
        """Traduce y guarda el proyecto. Devuelve
        (ruta del resultado, código del archivo analizado, mensaje, errores)."""
        try:
            salida = proyecto.generar(traductor)
            if salida is None:
                for ruta in {e.ruta for e in proyecto.errores}:
                    editor = self._pestana_de(ruta)
                    if editor is not None:
                        editor.set_diagnostics(
                            Diagnostico(e.linea, e.columna, e.mensaje)
                            for e in proyecto.errores if e.ruta == ruta and e.linea)
                detalle = "\n".join(str(e)[:160] for e in proyecto.errores[:4])
                return "", None, f"NO SE GUARDÓ LA TRADUCCIÓN:\n{detalle}", proyecto.errores
            ruta = escribir_proyecto(salida, destino)
        except (OSError, ErrorFlexBison) as error:
            QMessageBox.warning(self, "No se pudo guardar la traducción", str(error))
            return "", None, f"EL RESULTADO NO SE PUDO GUARDAR EN:\n{destino}", []
        except Exception as error:
            QMessageBox.critical(self, "Error al traducir", f"{type(error).__name__}: {error}")
            return "", None, "NO SE PUDO GENERAR LA TRADUCCIÓN.", []

        carpeta = os.path.join(destino, salida.carpeta) if salida.carpeta else destino
        mensaje = (f"EL RESULTADO FUE GUARDADO EN LA CARPETA:\n{carpeta}\n"
                   f"Archivo: {salida.principal}")
        if salida.es_proyecto:
            modulos = sum(1 for a in salida.archivos
                          if not a.endswith(("__init__.py", "javaruntime.py")))
            mensaje += f"  ({modulos} módulos del proyecto)"
        if proyecto.avisos:
            mensaje += "\n" + "\n".join(f"AVISO: {a}" for a in proyecto.avisos[:3])
        return ruta, salida.archivos[salida.principal], mensaje, []

    @staticmethod
    def _linea_token_error(analizador):
        token = MainWindow._token_del_error(analizador) if analizador else None
        return (token.linea, token.columna) if token else (0, 0)

    @staticmethod
    def _marcar_error_sintactico_final(editor, errores, analizador, errores_lexicos):
        if editor is None:
            return
        diagnosticos = [
            Diagnostico(error.linea, error.columna, f"{error.mensaje}: {error.lexema}",
                        len(error.lexema))
            for error in errores_lexicos
        ]
        token = MainWindow._token_del_error(analizador) if errores else None
        if token:
            diagnosticos.append(
                Diagnostico(token.linea, token.columna, errores[0][2], len(token.lexema))
            )
        if diagnosticos:
            editor.set_diagnostics(diagnosticos)

    # ------------------------------------------------------------------ #
    # análisis semántico (gramática + acciones + programa)

    def _pestana_de(self, path: str) -> "CodeEditor | None":
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            if os.path.abspath(tab.property("file_path") or "") == os.path.abspath(path):
                return tab
        return None

    def _leer_archivo(self, path: str) -> str:
        """Contenido del archivo; si está abierto en una pestaña, el de la
        pestaña (con sus cambios sin guardar)."""
        tab = self._pestana_de(path)
        if tab is not None:
            return tab.toPlainText()
        with open(path, encoding="utf-8") as f:
            return f.read()

    def _analisis_semantico(self, ruta_gramatica: str, ruta_acciones: str,
                            ruta_programa: str) -> None:
        try:
            textos = {
                "gramatica": self._leer_archivo(ruta_gramatica),
                "acciones": self._leer_archivo(ruta_acciones),
                "programa": self._leer_archivo(ruta_programa),
            }
        except OSError as e:
            QMessageBox.warning(self, "No se pudo abrir el archivo", str(e))
            return
        nombres = {
            "gramatica": os.path.basename(ruta_gramatica),
            "acciones": os.path.basename(ruta_acciones),
            "programa": os.path.basename(ruta_programa),
        }

        gramatica = self._cargar_gramatica(textos["gramatica"])
        if gramatica is None:
            return
        if not gramatica.es_aumentada():
            QMessageBox.warning(
                self, "Gramática no aumentada",
                "El análisis semántico LR necesita una gramática aumentada: "
                "la primera producción debe ser de la forma S' → S $.",
            )
            return

        try:
            acciones = TablaAcciones(gramatica).cargar_desde_texto(textos["acciones"])
        except ErrorAccionSemantica as e:
            QMessageBox.warning(self, f"Acciones semánticas inválidas — {nombres['acciones']}",
                                str(e))
            return

        lexer = Lexer()
        tokens = lexer.lexerFuente(textos["programa"])
        try:
            analizador = AnaSemLR(tokens, gramatica, acciones)
        except Exception as e:
            QMessageBox.critical(
                self, "Error al preparar el análisis semántico", f"{type(e).__name__}: {e}")
            return

        aceptada, errores_sintacticos = False, []
        try:
            aceptada = analizador.analizar(mostrar=False)
        except SyntaxError as e:
            linea, columna = self._linea_token_error(analizador)
            errores_sintacticos.append((linea, columna, str(e)))
        except Exception as e:
            QMessageBox.critical(
                self, "Error en el análisis semántico", f"{type(e).__name__}: {e}")
            return

        editor = self._pestana_de(ruta_programa)
        if editor is not None:
            self._marcar_error_sintactico_final(
                editor, errores_sintacticos, analizador, lexer.tablaErrores)

        self._mostrar_resultado(
            AnalizadorSemanticoWindow(
                None,
                analizador=analizador,
                tabla=analizador.tablaAS,
                tokens=tokens,
                textos=textos,
                nombres=nombres,
                aceptada=aceptada and not lexer.tablaErrores,
                errores_lexicos=lexer.tablaErrores,
                errores_sintacticos=errores_sintacticos,
            )
        )

    def _cargar_gramatica(self, text: str) -> "Gramatica | None":
        """Gramatica solo sabe leer desde un archivo, así que se usa uno temporal.
        Si hay error avisa al usuario y devuelve None (también si no se pudo
        leer el archivo, es decir, si text es None)."""
        if text is None:
            return None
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

    def _show_analisis_sintactico(self, ruta_gramatica: str, ruta_programa: str) -> None:
        """Analiza un programa fuente con la gramática elegida."""
        texto = self._leer_o_avisar(ruta_gramatica)
        gramatica = self._cargar_gramatica(texto) if texto is not None else None
        if gramatica is None:
            return

        if not gramatica.es_aumentada():
            QMessageBox.warning(
                self, "Gramática no aumentada",
                "El análisis sintáctico LR necesita una gramática aumentada: "
                "la primera producción debe ser de la forma S' → S $.",
            )
            return

        code, programa, editor = self._programa(ruta_programa)
        if code is None:
            return
        self._run_analisis_sintactico(gramatica, code, programa, editor)

    @staticmethod
    def _token_del_error(analizador):
        """Token donde se detuvo el análisis LR: el último registro de la traza
        dice cuánta entrada faltaba. Si era el "$", se usa el último token real."""
        if not analizador.hist_entrada:
            return None
        tira = analizador.tiraTokens
        total = len(tira) if tira and tira[-1] == "$" else len(tira) + 1
        indice = total - len(analizador.hist_entrada[-1])
        reales = [token for token in tira[:indice + 1] if token != "$"]
        return reales[-1] if reales else None

    def _run_analisis_sintactico(self, gramatica, code: str, programa: str,
                                 editor: "CodeEditor | None" = None) -> None:
        lexer = Lexer()
        tokens = lexer.lexerFuente(code)
        if editor is not None:
            self._marcar_errores_lexicos(editor, lexer.tablaErrores)
        # if lexer.tablaErrores:
        #     QMessageBox.warning(
        #         self, "Errores léxicos",
        #         f"{programa} tiene {len(lexer.tablaErrores)} error(es) léxico(s); "
        #         "corrígelos antes del análisis sintáctico (F5 sobre el .java los muestra).",
        #     )
        #     return

        try:
            analizador = AnaSinLR(tokens, gramatica)
        except Exception as e:
            QMessageBox.critical(
                self, "Error al preparar el análisis sintáctico",
                f"{type(e).__name__}: {e}",
            )
            return

        # un error sintáctico no es un fallo: la traza queda registrada hasta ahí
        errores_sintacticos = []
        try:
            aceptada, mensaje = analizador.analizar(mostrar=False), ""
        except SyntaxError as e:
            aceptada, mensaje = False, str(e)
            token = self._token_del_error(analizador)
            linea, columna = (token.linea, token.columna) if token else (0, 0)
            errores_sintacticos.append((linea, columna, mensaje))
            if editor is not None and token is not None:
                editor.set_diagnostics([
                    Diagnostico(token.linea, token.columna, mensaje, len(token.lexema))
                ])
        except Exception as e:
            QMessageBox.critical(
                self, "Error en el análisis sintáctico", f"{type(e).__name__}: {e}")
            return

        if aceptada and lexer.tablaErrores:
            mensaje = (
                f"El análisis sintáctico terminó, pero se encontraron "
                f"{len(lexer.tablaErrores)} error(es) léxico(s)."
            )
        self._mostrar_resultado(
            AnalisisSintacticoWindow(
                None,
                analizador,
                aceptada and not lexer.tablaErrores,
                mensaje,
                programa,
                errores_lexicos=lexer.tablaErrores,
                errores_sintacticos=errores_sintacticos,
            )
        )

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
        border = border_for(sidebar_bg)
        # pestañas inactivas en gris (tab.inactiveForeground de VS Code)
        muted = MUTED_TEXT if not is_dark(sidebar_bg) else rgba(text_color, 0.6)
        menu_border = "#cecece" if not is_dark(workspace_bg) else tint(workspace_bg, 50)

        escala.estilo(self, f"""
            QMainWindow {{ background-color: {workspace_bg}; }}
            QMenuBar {{
                background-color: {titlebar_bg}; color: {text_color};
                border: none; border-bottom: 1px solid {border};
                padding: 2px 4px; font-size: 13px;
            }}
            QMenuBar::item {{ background: transparent; padding: 4px 8px; border-radius: 4px; }}
            QMenuBar::item:selected, QMenuBar::item:pressed {{ background-color: {button_bg}; }}
            QMenu {{
                background-color: {workspace_bg}; color: {text_color};
                border: 1px solid {menu_border}; padding: 4px 0; font-size: 13px;
            }}
            QMenu::item {{ padding: 5px 30px 5px 24px; background: transparent; }}
            QMenu::item:selected {{ background-color: {button_bg}; color: {text_color}; }}
            QMenu::separator {{ height: 1px; background: {border}; margin: 4px 0; }}
            QTabWidget::pane {{
                border: none; border-top: 1px solid {border}; top: -1px;
                background-color: {workspace_bg};
            }}
            QTabBar {{ background-color: {sidebar_bg}; }}
            QTabBar::tab {{
                background-color: {sidebar_bg}; color: {muted};
                height: 35px; padding: 0 6px 0 10px; font-size: 13px;
                border: none; border-right: 1px solid {border};
                border-top: 1px solid {sidebar_bg}; border-bottom: 1px solid {border};
            }}
            QTabBar::tab:hover {{ background-color: {workspace_bg}; }}
            QTabBar::tab:selected {{
                background-color: {workspace_bg}; color: {text_color};
                border-top: 1px solid {ACCENT}; border-bottom: 1px solid {workspace_bg};
            }}
            QTabBar QToolButton {{ border: none; border-radius: 4px; background: transparent; }}
            QTabBar QToolButton:hover {{ background-color: {button_bg}; }}
            QSplitter::handle {{ background-color: {border}; }}
            QStatusBar {{
                background-color: {titlebar_bg}; color: {text_color};
                border-top: 1px solid {border}; font-size: 12px; min-height: 22px;
            }}
            QStatusBar::item {{ border: none; }}
            QStatusBar QLabel {{ color: {text_color}; padding: 0 8px; font-size: 12px; }}
            {scrollbar_qss(text_color)}
            {controls_qss(colors)}
        """)

        # propagar a los sub-widgets
        self.explorer.apply_colors({
            "sidebar_bg": sidebar_bg,
            "button_bg": button_bg,
            "text_color": text_color,
            "selection_bg": selection_bg,
        })
        self.panel_salida.apply_colors(colors)
        for i in range(self.tabs.count()):
            editor = self.tabs.widget(i)
            if isinstance(editor, CodeEditor):
                editor.apply_colors(workspace_bg, text_color, selection_bg)
        self._close_icon = _icono_cerrar(text_color)
        for i in range(self.tabs.count()):
            btn = self.tabs.tabBar().tabButton(i, self.tabs.tabBar().ButtonPosition.RightSide)
            if btn is not None:
                btn.setIcon(self._close_icon)
        if getattr(self.tabs, "_hints", None):
            self.tabs.set_watermark(self.tabs._hints, text_color)

        escala.estilo(self.run_button, f"""
            QToolButton {{ border: none; border-radius: 4px; margin-right: 4px; }}
            QToolButton:hover {{ background-color: {button_bg}; }}
        """)

    # ------------------------------------------------------------------ #
    # barra de estado

    def _update_status_bar(self):
        editor = self._current_editor()
        hay_editor = isinstance(editor, CodeEditor)
        for label in (self.status_cursor, self.status_zoom, self.status_encoding,
                      self.status_eol, self.status_language):
            label.setVisible(hay_editor)
        if not hay_editor:
            return
        cursor = editor.textCursor()
        self.status_cursor.setText(f"Ln {cursor.blockNumber() + 1}, Col {cursor.positionInBlock() + 1}")
        path = editor.property("file_path") or ""
        self.status_zoom.setText(f"Zoom {round(100 * escala.factor())}%")
        if self._es_generado(editor):
            lenguaje = "Python (sin guardar)"
        elif path.lower().endswith(".py"):
            lenguaje = "Python"
        else:
            lenguaje = "Java" if path.lower().endswith(".java") else "Plain Text"
        self.status_language.setText(lenguaje)

    # ------------------------------------------------------------------ #
    # zoom

    def _al_cambiar_zoom(self, razon: float):
        """Lo que no se ajusta solo: el ancho del explorador y lo pintado."""
        izquierda, derecha = self._splitter.sizes()
        if izquierda:
            total = izquierda + derecha
            izquierda = min(round(izquierda * razon), total * 2 // 3)
            self._splitter.setSizes([izquierda, total - izquierda])
        bar = self.tabs.tabBar()
        for i in range(self.tabs.count()):
            btn = bar.tabButton(i, bar.ButtonPosition.RightSide)
            if btn is not None:
                self._medir_boton_cerrar(btn)
                bar.setTabButton(i, bar.ButtonPosition.RightSide, btn)  # recoloca
                btn.show()
        self._update_status_bar()
        self.tabs.update()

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

    # ------------------------------------------------------------------ #
    # persistencia de la sesión: ventana, pestañas y última tarea

    def _guardar_sesion(self):
        def texto(datos: QByteArray) -> str:
            return base64.b64encode(bytes(datos)).decode("ascii")

        pestanas, activa = [], -1
        for i in range(self.tabs.count()):
            editor = self.tabs.widget(i)
            if self._es_generado(editor):   # una traducción sin guardar no se recuerda
                continue
            if i == self.tabs.currentIndex():
                activa = len(pestanas)
            pestanas.append({"ruta": editor.property("file_path"),
                             "cursor": editor.textCursor().position()})
        seleccion = self._algoritmo_seleccionado
        if self._motor_transpilador is not None:
            tarea = f"transpilador_{self._motor_transpilador}"
        else:
            tarea = seleccion[1].id if seleccion else None
        self.settings.set_session({
            "geometria": texto(self.saveGeometry()),
            "divisor": texto(self._splitter.saveState()),
            "explorador": not self.explorer.isHidden(),
            "pestanas": pestanas,
            "activa": activa,
            "algoritmo": tarea,
        })

    def _restaurar_sesion(self):
        sesion = self.settings.get_session()
        try:
            if sesion.get("geometria"):
                self.restoreGeometry(QByteArray(base64.b64decode(sesion["geometria"])))
            if sesion.get("divisor"):
                self._splitter.restoreState(QByteArray(base64.b64decode(sesion["divisor"])))
            self.explorer.setVisible(sesion.get("explorador", True))

            for fase in FASES:
                for algoritmo in fase.algoritmos:
                    if algoritmo.id == sesion.get("algoritmo"):
                        self._algoritmo_seleccionado = (fase, algoritmo)
                        self.run_button.setToolTip(f"Iniciar {algoritmo.nombre}  —  F5")

            for motor in MOTORES:
                if sesion.get("algoritmo") == f"transpilador_{motor}":
                    self._marcar_motor(motor)

            activa = None
            for i, pestana in enumerate(sesion.get("pestanas", [])):
                ruta = pestana.get("ruta")
                if not ruta or not os.path.isfile(ruta):
                    continue
                try:
                    self._leer_archivo(ruta)
                except (OSError, UnicodeError):
                    continue
                self.open_file(ruta)
                editor = self._pestana_de(ruta)
                cursor = editor.textCursor()
                cursor.setPosition(
                    min(int(pestana.get("cursor", 0)), editor.document().characterCount() - 1))
                editor.setTextCursor(cursor)
                if i == sesion.get("activa"):
                    activa = editor
            if activa is not None:
                self.tabs.setCurrentWidget(activa)
        except (TypeError, ValueError, AttributeError):
            pass  # una sesión dañada no debe impedir que la aplicación abra

    def _confirmar_salida(self) -> bool:
        """Pregunta por los cambios sin guardar; False si se cancela la salida."""
        if not self._resolver_traduccion("¿Guardar la traducción a Python antes de salir?"):
            return False
        activa = self.tabs.currentIndex()
        for i in range(self.tabs.count()):
            editor = self.tabs.widget(i)
            if self._es_generado(editor) or not editor.document().isModified():
                continue
            self.tabs.setCurrentIndex(i)
            ruta = editor.property("file_path")
            botones = QMessageBox.StandardButton
            respuesta = QMessageBox.question(
                self, "Cambios sin guardar",
                f"¿Guardar los cambios de {os.path.basename(ruta)} antes de salir?",
                botones.Save | botones.Discard | botones.Cancel, botones.Save)
            if respuesta == botones.Cancel:
                return False
            if respuesta == botones.Save:
                try:
                    self.save_current_file()
                except OSError as error:
                    QMessageBox.warning(self, "No se pudo guardar el archivo", str(error))
                    return False
        self.tabs.setCurrentIndex(activa)      # la que se restaurará al volver
        return True

    def closeEvent(self, event):
        if not self._confirmar_salida():
            event.ignore()
            return
        self._guardar_sesion()
        current_folder = self.explorer.current_root_folder()
        self.settings.set_last_folder(current_folder)
        self.settings.sync()
        # las ventanas de resultados no tienen padre: sin esto seguirían abiertas
        for ventana in QApplication.topLevelWidgets():
            if ventana is not self:
                ventana.close()
        super().closeEvent(event)

    # ------------------------------------------------------------------ #
    # manejo de pestañas / archivos

    def open_file(self, path: str):
        if not path.lower().endswith((".java", ".txt", ".l", ".y", ".py")):
            QMessageBox.warning(
                self, "Archivo no válido",
                "Solo se admiten archivos .java, .txt, .l, .y y .py",
            )
            return

        abierta = self._pestana_de(path)
        if abierta is not None:
            self.tabs.setCurrentWidget(abierta)
            return

        editor = CodeEditor()
        editor.apply_colors(
            self.colors["workspace_bg"], self.colors["text_color"], self.colors["selection_bg"]
        )
        if path.lower().endswith(".py"):
            editor.usar_python()
        elif not path.lower().endswith(".java"):
            editor.highlighter.setDocument(None)
        try:
            with open(path, "r", encoding="utf-8") as f:
                editor.setPlainText(f.read())
        except (OSError, UnicodeDecodeError) as e:
            QMessageBox.critical(self, "Error al abrir", str(e))
            return

        editor.document().setModified(False)
        editor.setProperty("file_path", path)
        editor.cursorPositionChanged.connect(self._update_status_bar)
        filename = os.path.basename(path)
        index = self.tabs.addTab(editor, icono_para_archivo(path), filename)
        self._add_close_button(editor)
        self.tabs.setCurrentIndex(index)

    def _add_close_button(self, editor):
        """Botón "x" propio (el de Fusion no se parece al de VS Code); cierra la
        pestaña igual que antes, por el mismo _close_tab."""
        # sin escala.seguir: un ajuste que capture el botón forma un ciclo que Python
        # recoge aunque Qt siga usando el botón, y el clic en la "x" cerraba la app
        btn = QToolButton()
        btn.setIcon(self._close_icon)
        self._medir_boton_cerrar(btn)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip("Close")
        btn.clicked.connect(lambda: self._close_tab(self.tabs.indexOf(editor)))
        bar = self.tabs.tabBar()
        bar.setTabButton(self.tabs.indexOf(editor), bar.ButtonPosition.RightSide, btn)

    @staticmethod
    def _medir_boton_cerrar(btn: QToolButton) -> None:
        btn.setIconSize(QSize(escala.px(16), escala.px(16)))
        btn.setFixedSize(escala.px(20), escala.px(20))

    def _close_tab(self, index: int):
        self.tabs.removeTab(index)

    def _cerrar_archivos_abiertos(self) -> bool:
        """Cierra las pestañas al cambiar de tarea, preguntando por cambios sin guardar."""
        if not self._resolver_traduccion("¿Guardar la traducción a Python antes de cerrarla?"):
            return False
        abiertos = [self.tabs.widget(i) for i in range(self.tabs.count())]
        for editor in [e for e in abiertos if not self._es_generado(e)]:
            if editor.document().isModified():
                respuesta = QMessageBox.question(
                    self,
                    "Cambios sin guardar",
                    f"¿Guardar los cambios de {os.path.basename(editor.property('file_path') or 'archivo')} antes de cerrar?",
                    QMessageBox.StandardButton.Save
                    | QMessageBox.StandardButton.Discard
                    | QMessageBox.StandardButton.Cancel,
                    QMessageBox.StandardButton.Save,
                )
                if respuesta == QMessageBox.StandardButton.Cancel:
                    return False
                if respuesta == QMessageBox.StandardButton.Save:
                    path = editor.property("file_path")
                    try:
                        with open(path, "w", encoding="utf-8") as archivo:
                            archivo.write(editor.toPlainText())
                    except OSError as error:
                        QMessageBox.warning(self, "No se pudo guardar el archivo", str(error))
                        return False
                    editor.document().setModified(False)
            self._close_tab(self.tabs.indexOf(editor))
        self._quitar_traduccion()
        return True

    def _current_editor(self) -> CodeEditor | None:
        return self.tabs.currentWidget()

    def save_current_file(self):
        editor = self._current_editor()
        if editor is None:
            return
        if self._es_generado(editor):
            self.guardar_traduccion()
            return
        path = editor.property("file_path")
        if not path:
            self.save_current_file_as()
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(editor.toPlainText())
        editor.document().setModified(False)

    def save_current_file_as(self):
        editor = self._current_editor()
        if editor is None:
            return
        if self._es_generado(editor):
            self.guardar_traduccion()
            return
        filtros = "Java Files (*.java);;Flex Files (*.l);;Bison Files (*.y);;Text Files (*.txt)"
        if editor.es_python:
            filtros = "Python Files (*.py);;" + filtros
        path, selected = QFileDialog.getSaveFileName(self, "Guardar como", "", filtros)
        if path:
            if not path.lower().endswith((".java", ".txt", ".l", ".y", ".py")):
                extension = {
                    "*.py": ".py",
                    "*.java": ".java",
                    "*.l": ".l",
                    "*.y": ".y",
                    "*.txt": ".txt",
                }.get(selected[selected.find("*"):].rstrip(")"), ".java")
                path += extension
            with open(path, "w", encoding="utf-8") as f:
                f.write(editor.toPlainText())
            editor.document().setModified(False)
            editor.setProperty("file_path", path)
            index = self.tabs.currentIndex()
            self.tabs.setTabText(index, os.path.basename(path))
            self.tabs.setTabIcon(index, icono_para_archivo(path))
            self._update_status_bar()

    def _toggle_explorer(self):
        self.explorer.setVisible(not self.explorer.isVisible())
        
    def _show_credits(self):
        credits_dialog = credits_window(self)
        credits_dialog.exec()