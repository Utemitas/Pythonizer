import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QToolButton,
    QTreeView, QMessageBox, QFileDialog, QFileIconProvider
)
from PyQt6.QtCore import Qt, pyqtSignal, QDir, QFileInfo, QRectF, QSize, QPointF
from PyQt6.QtGui import (
    QIcon, QFileSystemModel, QPixmap, QPainter, QPainterPath, QColor, QPen, QPolygonF
)

from presentacion.comun import escala
from presentacion.comun.settings import DEFAULT_COLORS, rgba, mix, tint
from presentacion.comun.logo import python_logo_path, LOGO_SIZE
from presentacion.comun.palette_panel import NamePrompt

# colores del "Material Icon Theme" de VS Code
MATERIAL_FOLDER = "#90a4ae"
MATERIAL_FOLDER_FRONT = "#b0bec5"
MATERIAL_JAVA = "#f44336"
MATERIAL_DOCUMENT = "#42a5f5"
MATERIAL_PYTHON = "#3c78aa"


def _es_claro(color_hex: str) -> bool:
    """True si el color es claro (luminancia > 50%)."""
    c = QColor(color_hex)
    return (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) > 127


def _lienzo(tam: int = 64):
    pix = QPixmap(tam, tam)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    return pix, p


def _icono_java() -> QIcon:
    """Taza roja con vapor, como el icono de .java del Material Icon Theme."""
    pix, p = _lienzo()
    color = QColor(MATERIAL_JAVA)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    taza = QPainterPath()
    taza.moveTo(8, 30)
    taza.lineTo(44, 30)
    taza.cubicTo(44, 46, 38, 53, 26, 53)
    taza.cubicTo(14, 53, 8, 46, 8, 30)
    p.drawPath(taza)
    p.drawRoundedRect(QRectF(4, 55, 46, 5), 2.5, 2.5)       # plato
    trazo = QPen(color, 5)
    trazo.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(trazo)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(QRectF(36, 32, 18, 15), -100 * 16, 200 * 16)  # asa
    for x in (19, 31):                                       # vapor
        humo = QPainterPath(QPointF(x, 24))
        humo.cubicTo(x - 6, 18, x + 6, 13, x, 5)
        p.drawPath(humo)
    p.end()
    return QIcon(pix)


def _icono_python() -> QIcon:
    """El logo de Python, como el icono de .py del Material Icon Theme."""
    pix, p = _lienzo()
    p.scale(pix.width() / LOGO_SIZE, pix.height() / LOGO_SIZE)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(MATERIAL_PYTHON))
    p.drawPath(python_logo_path())
    p.end()
    return QIcon(pix)


def _icono_texto() -> QIcon:
    """Hoja azul con renglones (icono "document" del Material Icon Theme, el de .txt)."""
    pix, p = _lienzo()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(MATERIAL_DOCUMENT))
    hoja = QPainterPath()
    hoja.moveTo(14, 4)
    hoja.lineTo(38, 4)
    hoja.lineTo(54, 20)
    hoja.lineTo(54, 56)
    hoja.quadTo(54, 60, 50, 60)
    hoja.lineTo(14, 60)
    hoja.quadTo(10, 60, 10, 56)
    hoja.lineTo(10, 8)
    hoja.quadTo(10, 4, 14, 4)
    p.drawPath(hoja)
    p.setBrush(QColor(255, 255, 255, 110))                   # esquina doblada
    doblez = QPainterPath(QPointF(38, 4))
    doblez.lineTo(38, 20)
    doblez.lineTo(54, 20)
    doblez.closeSubpath()
    p.drawPath(doblez)
    renglon = QPen(QColor("#ffffff"), 4)
    renglon.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(renglon)
    for y, ancho in ((32, 26), (41, 26), (50, 18)):
        p.drawLine(QPointF(19, y), QPointF(19 + ancho, y))
    p.end()
    return QIcon(pix)


def _icono_carpeta(abierta: bool) -> QIcon:
    """Carpeta gris azulada del Material Icon Theme (cerrada o abierta)."""
    pix, p = _lienzo()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(MATERIAL_FOLDER))
    fondo = QPainterPath()
    fondo.moveTo(6, 14)
    fondo.quadTo(6, 10, 10, 10)
    fondo.lineTo(24, 10)
    fondo.lineTo(30, 16)
    fondo.lineTo(54, 16)
    fondo.quadTo(58, 16, 58, 20)
    fondo.lineTo(58, 50)
    fondo.quadTo(58, 54, 54, 54)
    fondo.lineTo(10, 54)
    fondo.quadTo(6, 54, 6, 50)
    fondo.closeSubpath()
    p.drawPath(fondo)
    p.setBrush(QColor(MATERIAL_FOLDER_FRONT))
    frente = QPainterPath()
    if abierta:  # la tapa se inclina hacia adelante
        frente.moveTo(14, 26)
        frente.lineTo(62, 26)
        frente.lineTo(54, 54)
        frente.lineTo(6, 54)
        frente.closeSubpath()
    else:
        frente.addRoundedRect(QRectF(6, 22, 52, 32), 4, 4)
    p.drawPath(frente)
    p.end()
    return QIcon(pix)


def icono_para_archivo(path: str) -> QIcon:
    """Icono de archivo según la extensión (lo usan el explorer y las pestañas)."""
    if path.lower().endswith(".py"):
        return _icono_python()
    return _icono_java() if path.lower().endswith(".java") else _icono_texto()


def _icono_accion(tipo: str, color: str) -> QIcon:
    """Iconos de contorno de la barra del explorer, al estilo de los codicons:
    'new_file', 'new_folder', 'refresh', 'collapse'."""
    pix, p = _lienzo()
    pen = QPen(QColor(color), 4)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)

    def mas(cx, cy, r=8):
        p.drawLine(QPointF(cx - r, cy), QPointF(cx + r, cy))
        p.drawLine(QPointF(cx, cy - r), QPointF(cx, cy + r))

    if tipo == "new_file":
        hoja = QPainterPath(QPointF(30, 56))
        hoja.lineTo(12, 56)
        hoja.lineTo(12, 8)
        hoja.lineTo(34, 8)
        hoja.lineTo(48, 22)
        hoja.lineTo(48, 34)
        hoja.moveTo(34, 8)
        hoja.lineTo(34, 22)
        hoja.lineTo(48, 22)
        p.drawPath(hoja)
        mas(48, 50)
    elif tipo == "new_folder":
        carpeta = QPainterPath(QPointF(32, 52))
        carpeta.lineTo(6, 52)
        carpeta.lineTo(6, 12)
        carpeta.lineTo(24, 12)
        carpeta.lineTo(30, 20)
        carpeta.lineTo(56, 20)
        carpeta.lineTo(56, 34)
        p.drawPath(carpeta)
        mas(50, 48)
    elif tipo == "refresh":
        p.drawArc(QRectF(12, 12, 40, 40), 60 * 16, 290 * 16)
        flecha = QPainterPath(QPointF(42, 6))
        flecha.lineTo(44, 17)
        flecha.lineTo(33, 19)
        p.drawPath(flecha)
    elif tipo == "collapse":
        p.drawRect(QRectF(16, 16, 38, 38))
        trasero = QPainterPath(QPointF(8, 44))
        trasero.lineTo(8, 8)
        trasero.lineTo(44, 8)
        p.drawPath(trasero)
        p.drawLine(QPointF(25, 35), QPointF(45, 35))
    p.end()
    return QIcon(pix)


class IconosDelExplorador(QFileIconProvider):
    """Iconos del Material Icon Theme: carpeta (cerrada; la abierta la pone el
    modelo según el árbol), taza para .java y documento para .txt."""

    def __init__(self):
        super().__init__()
        self.carpeta = _icono_carpeta(abierta=False)
        self.carpeta_abierta = _icono_carpeta(abierta=True)
        self._java = _icono_java()
        self._texto = _icono_texto()
        self._python = _icono_python()

    def icon(self, arg):
        if isinstance(arg, QFileInfo):
            if arg.isDir():
                return self.carpeta
            return {"java": self._java, "py": self._python}.get(
                arg.suffix().lower(), self._texto)
        if arg == QFileIconProvider.IconType.Folder:
            return self.carpeta
        return self._texto


class ExplorerTree(QTreeView):
    """QTreeView con la apariencia del explorer de VS Code: chevrons en lugar
    de triángulos y hover/selección de fila completa. Como en VS Code, un solo
    clic sobre una carpeta la abre o la cierra."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._hover_bg = QColor("#f2f2f2")
        self._selected_bg = QColor("#e4e6f1")
        self._chevron = QColor("#3b3b3b")
        self._hover_row = None
        self.setMouseTracking(True)
        self.setExpandsOnDoubleClick(False)  # si no, el doble clic la volvería a cerrar

    def set_row_colors(self, hover_bg: str, selected_bg: str, chevron: str):
        self._hover_bg, self._selected_bg = QColor(hover_bg), QColor(selected_bg)
        self._chevron = QColor(chevron)
        self.viewport().update()

    def mouseMoveEvent(self, event):
        idx = self.indexAt(event.position().toPoint())
        row = idx if idx.isValid() else None
        if row != self._hover_row:
            self._hover_row = row
            self.viewport().update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position().toPoint()
        idx = self.indexAt(pos)
        # el clic sobre el chevron ya lo maneja Qt; aquí, el resto de la fila
        if idx.isValid() and pos.x() >= self.visualRect(idx).left() and self.model().isDir(idx):
            self.setExpanded(idx, not self.isExpanded(idx))

    def leaveEvent(self, event):
        self._hover_row = None
        self.viewport().update()
        super().leaveEvent(event)

    def drawRow(self, painter, option, index):
        # fondo de la fila completa (incluida la zona de sangría)
        full = QRectF(0, option.rect.top(), self.viewport().width(), option.rect.height())
        if self.selectionModel().isSelected(index):
            painter.fillRect(full, self._selected_bg)
        elif self._hover_row is not None and index == self._hover_row:
            painter.fillRect(full, self._hover_bg)
        super().drawRow(painter, option, index)

    def drawBranches(self, painter, rect, index):
        # sin llamar a super(): el fondo ya lo pinta drawRow y aquí solo va el chevron
        if not self.model().hasChildren(index):
            return
        size = 4.0 * escala.factor()
        cx = rect.right() - self.indentation() / 2 + 1
        cy = rect.center().y() + 0.5
        pen = QPen(self._chevron, 1.3 * escala.factor())
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(pen)
        if self.isExpanded(index):
            pts = [QPointF(cx - size, cy - size / 2), QPointF(cx, cy + size / 2), QPointF(cx + size, cy - size / 2)]
        else:
            pts = [QPointF(cx - size / 2, cy - size), QPointF(cx + size / 2, cy), QPointF(cx - size / 2, cy + size)]
        painter.drawPolyline(QPolygonF(pts))
        painter.restore()


class JavaFileSystemModel(QFileSystemModel):
    # Modelo con carpetas, fuentes Java/Flex/Bison/Python y archivos de texto.
    def __init__(self, parent=None):
        super().__init__(parent)
        self._abiertas: set[str] = set()  # carpetas expandidas (icono de carpeta abierta)
        self.mostrar_python(False)
        self.setNameFilterDisables(False)  # oculta en vez de solo deshabilitar
        self.setFilter(
            QDir.Filter.AllDirs | QDir.Filter.Files
            | QDir.Filter.NoDotAndDotDot
        )

    def mostrar_python(self, visible: bool) -> None:
        """Los .py solo se listan en el transpilador: las carpetas de las fases
        incluyen código de la propia aplicación."""
        self.setNameFilters(["*.java", "*.txt", "*.l", "*.y"] + (["*.py"] if visible else []))

    def set_expanded(self, index, abierta: bool):
        path = self.filePath(index)
        (self._abiertas.add if abierta else self._abiertas.discard)(path)
        self.dataChanged.emit(index, index, [Qt.ItemDataRole.DecorationRole])

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if (role == Qt.ItemDataRole.DecorationRole and index.column() == 0
                and self.filePath(index) in self._abiertas):
            provider = self.iconProvider()
            if isinstance(provider, IconosDelExplorador):
                return provider.carpeta_abierta
        return super().data(index, role)


class ExplorerPanel(QWidget):
    fileOpened = pyqtSignal(str)          # emitido al doble click en un archivo soportado
    rootChanged = pyqtSignal(str)         # emitido al abrir una carpeta nueva

    def __init__(self, parent=None):
        super().__init__(parent)
        self._root_path = None

        self.model = JavaFileSystemModel()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # --- título "EXPLORER" (como la cabecera de la barra lateral de VS Code) ---
        header = QWidget()
        header.setObjectName("explorerHeader")
        header_layout = QHBoxLayout(header)

        title = QLabel("EXPLORER")
        header_layout.addWidget(title)
        header_layout.addStretch()
        layout.addWidget(header)

        # --- sección con el nombre de la carpeta + botones de acción ---
        toolbar = QWidget()
        toolbar.setObjectName("explorerSection")
        toolbar_layout = QHBoxLayout(toolbar)

        self.section_label = QLabel("NO FOLDER OPENED")
        self.section_label.setObjectName("sectionLabel")
        toolbar_layout.addWidget(self.section_label)
        toolbar_layout.addStretch()

        # los iconos de los botones se ponen en apply_colors (siguen al tema)
        self.btn_new_file = self._make_button("", "Nuevo archivo", self._on_new_file)
        self.btn_new_folder = self._make_button("", "Nueva carpeta", self._on_new_folder)
        self.btn_refresh = self._make_button("", "Refrescar explorador", self._on_refresh)
        self.btn_collapse_all = self._make_button("", "Colapsar carpetas", self._on_collapse_all)

        for b in (self.btn_new_file, self.btn_new_folder, self.btn_refresh, self.btn_collapse_all):
            toolbar_layout.addWidget(b)

        layout.addWidget(toolbar)

        # --- árbol ---
        self.tree = ExplorerTree()
        self.tree.setModel(self.model)
        self.tree.setHeaderHidden(True)
        self.model.setIconProvider(IconosDelExplorador())
        self.tree.expanded.connect(lambda idx: self.model.set_expanded(idx, True))
        self.tree.collapsed.connect(lambda idx: self.model.set_expanded(idx, False))
        # Ocultar columnas de tamaño/tipo/fecha, solo queremos el nombre
        for col in range(1, 4):
            self.tree.hideColumn(col)
        self.tree.setAnimated(True)
        # Solo permitir renombrar con F2 (EditKeyPressed). Si dejamos el
        # trigger por defecto (DoubleClicked), Qt entra en modo "renombrar"
        # al hacer doble clic y el archivo nunca llega a abrirse.
        self.tree.setEditTriggers(QTreeView.EditTrigger.EditKeyPressed)
        # un solo clic abre el archivo (clicked); activated cubre la tecla Enter.
        # Si llegan los dos, el segundo solo enfoca la pestaña ya abierta.
        self.tree.clicked.connect(self._on_activate)
        self.tree.activated.connect(self._on_activate)
        layout.addWidget(self.tree, 3)
        self._layout = layout

        self.apply_colors(DEFAULT_COLORS)

        def medidas():
            header.setFixedHeight(escala.px(35))
            header_layout.setContentsMargins(escala.px(20), 0, escala.px(8), 0)
            toolbar.setFixedHeight(escala.px(24))
            toolbar_layout.setContentsMargins(escala.px(20), 0, escala.px(8), 0)
            toolbar_layout.setSpacing(escala.px(2))
            self.tree.setIndentation(escala.px(16))
            self.tree.setIconSize(QSize(escala.px(16), escala.px(16)))

        escala.seguir(self, medidas)

    # ------------------------------------------------------------------ #
    # helpers

    def _make_button(self, text: str, tooltip: str, slot) -> QToolButton:
        btn = QToolButton()
        btn.setText(text)
        btn.setToolTip(tooltip)
        btn.setAutoRaise(True)
        def medidas():
            btn.setFixedSize(escala.px(22), escala.px(22))
            btn.setIconSize(QSize(escala.px(16), escala.px(16)))

        escala.seguir(btn, medidas)
        btn.clicked.connect(slot)
        return btn

    def apply_colors(self, colors: dict):
        """colors: sidebar_bg, button_bg, text_color, selection_bg"""
        sidebar_bg = colors.get("sidebar_bg", DEFAULT_COLORS["sidebar_bg"])
        button_bg = colors.get("button_bg", DEFAULT_COLORS["button_bg"])
        text_color = colors.get("text_color", DEFAULT_COLORS["text_color"])
        selection_bg = colors.get("selection_bg", DEFAULT_COLORS["selection_bg"])

        # Iconos de acción: gris oscuro de VS Code en temas claros; claros si es oscuro.
        color_icono = "#424242" if _es_claro(sidebar_bg) else "#c5c5c5"
        if color_icono != getattr(self, "_color_icono", None):
            self._color_icono = color_icono
            self.btn_new_file.setIcon(_icono_accion("new_file", color_icono))
            self.btn_new_folder.setIcon(_icono_accion("new_folder", color_icono))
            self.btn_refresh.setIcon(_icono_accion("refresh", color_icono))
            self.btn_collapse_all.setIcon(_icono_accion("collapse", color_icono))

        # hover y selección de fila completa, como en VS Code
        self.tree.set_row_colors(
            hover_bg=mix(button_bg, sidebar_bg, 0.5),
            selected_bg=selection_bg,
            chevron=text_color,
        )

        escala.estilo(self, f"""
            QWidget {{ background-color: {sidebar_bg}; }}
            QTreeView {{
                background-color: transparent;
                color: {text_color};
                border: none;
                font-size: 13px;
                outline: 0;
                show-decoration-selected: 0;
            }}
            QTreeView::branch {{ background: transparent; }}
            QTreeView::item {{ height: 22px; border: none; }}
            QTreeView::item:hover,
            QTreeView::item:selected,
            QTreeView::item:selected:active,
            QTreeView::item:selected:!active {{
                background: transparent;
                color: {text_color};
            }}
            QToolButton {{ color: {text_color}; border: none; border-radius: 5px; padding: 3px; }}
            QToolButton:hover {{ background-color: {rgba(button_bg, 0.9)}; }}
            QToolButton:pressed {{ background-color: {tint(button_bg, 6)}; }}
            QLabel {{ background-color: transparent; color: {text_color}; font-size: 11px; }}
            QLabel#sectionLabel {{ font-weight: 700; }}
            QToolTip {{
                background-color: {sidebar_bg}; color: {text_color};
                border: 1px solid #c8c8c8; padding: 2px 4px;
            }}
        """)

    def agregar_seccion(self, seccion: QWidget) -> None:
        """Pone ``seccion`` debajo del árbol."""
        self._layout.addWidget(seccion, 2)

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
        self.section_label.setText(os.path.basename(os.path.normpath(path)).upper() or path)
        self.rootChanged.emit(path)

    def open_folder_dialog(self):
        path = QFileDialog.getExistingDirectory(self.window(), "Abrir carpeta")
        if path:
            self.open_folder(path)

    def open_file_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self.window(), "Abrir archivo", "",
            "Archivos soportados (*.java *.txt *.l *.y *.py);;"
            "Java Files (*.java);;Flex Files (*.l);;Bison Files (*.y);;"
            "Python Files (*.py);;Text Files (*.txt)")
        if path:
            self.open_folder(os.path.dirname(path))
            self.fileOpened.emit(path)

    # ------------------------------------------------------------------ #
    # slots

    def _on_activate(self, index):
        path = self.model.filePath(index)
        if os.path.isfile(path) and path.lower().endswith((".java", ".txt", ".l", ".y", ".py")):
            self.fileOpened.emit(path)

    def _prompt(self) -> NamePrompt:
        """Cuadro flotante, hijo de la ventana principal (no del explorador, para
        no heredar su hoja de estilos)."""
        host = self.window()
        if getattr(self, "_name_prompt", None) is None or self._name_prompt.parent() is not host:
            self._name_prompt = NamePrompt(host)
        return self._name_prompt

    def _on_new_file(self):
        base_dir = self.current_directory()
        if not base_dir:
            QMessageBox.information(self.window(), "Sin carpeta", "Primero abre una carpeta (File → Open Folder).")
            return

        def normalizar(nombre: str) -> str:
            return nombre if nombre.lower().endswith((".java", ".txt")) else nombre + ".java"

        def validar(nombre: str):
            if not nombre:
                return "Escribe un nombre."
            if "/" in nombre or "\\" in nombre:
                return "El nombre no puede contener / ni \\."
            if os.path.exists(os.path.join(base_dir, normalizar(nombre))):
                return "Ese archivo ya existe."
            return None

        def crear(nombre: str):
            full_path = os.path.join(base_dir, normalizar(nombre))
            with open(full_path, "w", encoding="utf-8") as f:
                f.write("")
            self.fileOpened.emit(full_path)

        self._prompt().ask("Nuevo archivo", "NuevoArchivo.java", validar, crear)

    def _on_new_folder(self):
        base_dir = self.current_directory()
        if not base_dir:
            QMessageBox.information(self.window(), "Sin carpeta", "Primero abre una carpeta (File → Open Folder).")
            return

        def validar(nombre: str):
            if not nombre:
                return "Escribe un nombre."
            if "/" in nombre or "\\" in nombre:
                return "El nombre no puede contener / ni \\."
            if os.path.exists(os.path.join(base_dir, nombre)):
                return "Esa carpeta ya existe."
            return None

        def crear(nombre: str):
            os.makedirs(os.path.join(base_dir, nombre), exist_ok=False)

        self._prompt().ask("Nueva carpeta", "", validar, crear)

    def _on_refresh(self):
        if self._root_path:
            # Forzar refresco: reasignar rootPath re-lee el directorio
            self.model.setRootPath("")
            self.model.setRootPath(self._root_path)
            self.tree.setRootIndex(self.model.index(self._root_path))

    def _on_collapse_all(self):
        self.tree.collapseAll()