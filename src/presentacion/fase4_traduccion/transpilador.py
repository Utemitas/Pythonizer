"""
Transpilador: convierte el .java abierto (o su proyecto) a Python sin escribir
nada en disco. El resultado se revisa y se edita en pestañas del editor, y el
usuario decide si lo guarda o lo descarta.

``VistaTranspilador`` se mezcla en ``MainWindow``; ``PanelSalida`` es la sección
del explorador que lista los archivos generados.
"""

import os
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
    QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from infraestructura.comun.flex_bison import ErrorFlexBison
from aplicacion.fase4_traduccion.proyecto import ErrorProyecto, Proyecto, Salida, escribir, rutas_destino
from aplicacion.fase4_traduccion.traductores import TraductorBison, TraductorLR, nombre_bison, nombre_lr
from presentacion.comun import escala
from presentacion.comun.editor_widget import CodeEditor, Diagnostico
from presentacion.comun.explorer_panel import IconosDelExplorador, icono_para_archivo
from rutas import RESULTADOS, TESTS
from presentacion.comun.settings import ACCENT, ACCENT_HOVER, border_for, tint

CARPETA_TRANSPILADOR = os.path.join(TESTS, "transpilador")
# motor -> (nombre visible, traductor, cómo renombra identificadores)
MOTORES = {
    "lr": ("motor propio LR", TraductorLR, nombre_lr),
    "bison": ("motor Flex/Bison", TraductorBison, nombre_bison),
}
# se listan en el panel, pero no se abren solos
_AUXILIARES = ("__init__.py",)


@dataclass
class TraduccionPendiente:
    """Una traducción que todavía no está en disco."""
    entrada: str                                   # el .java del que salió
    salida: Salida
    editores: Dict[str, CodeEditor] = field(default_factory=dict)   # ruta relativa

    def contenido(self, relativa: str) -> str:
        editor = self.editores.get(relativa)
        return editor.toPlainText() if editor else self.salida.archivos[relativa]

    @property
    def editada(self) -> bool:
        return any(e.document().isModified() for e in self.editores.values())


class PanelSalida(QWidget):
    """Árbol de los archivos generados, con los botones de guardar y descartar."""

    abrir = pyqtSignal(str)            # ruta relativa del archivo elegido
    guardar = pyqtSignal()
    descartar = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panelSalida")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        caja = QVBoxLayout(self)

        titulo = QLabel("PYTHON SIN GUARDAR")
        titulo.setObjectName("tituloSalida")
        caja.addWidget(titulo)

        self.arbol = QTreeWidget()
        self.arbol.setHeaderHidden(True)
        self.arbol.itemClicked.connect(self._elegido)
        self.arbol.itemActivated.connect(self._elegido)
        caja.addWidget(self.arbol, 1)

        self.avisos = QLabel()
        self.avisos.setObjectName("avisosSalida")
        self.avisos.setWordWrap(True)
        caja.addWidget(self.avisos)

        botones = QHBoxLayout()
        self.boton_guardar = QPushButton("Guardar…")
        self.boton_guardar.setObjectName("guardarSalida")
        self.boton_guardar.clicked.connect(lambda: self.guardar.emit())
        self.boton_descartar = QPushButton("Descartar")
        self.boton_descartar.clicked.connect(lambda: self.descartar.emit())
        for boton in (self.boton_guardar, self.boton_descartar):
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
            botones.addWidget(boton)
        caja.addLayout(botones)

        def medidas():
            margen = escala.px(8)
            caja.setContentsMargins(margen, margen, margen, margen)
            caja.setSpacing(escala.px(6))
            botones.setSpacing(escala.px(6))
            self.arbol.setIndentation(escala.px(16))
            self.arbol.setIconSize(QSize(escala.px(16), escala.px(16)))

        escala.seguir(self, medidas)

    def apply_colors(self, colors: dict) -> None:
        fondo, texto = colors["sidebar_bg"], colors["text_color"]
        boton = colors["button_bg"]
        escala.estilo(self, f"""
            QWidget#panelSalida {{ border-top: 1px solid {border_for(fondo)}; }}
            QLabel#tituloSalida {{ font-size: 11px; font-weight: 700; color: {texto}; }}
            QLabel#avisosSalida {{ font-size: 11px; color: {texto}; }}
            QTreeWidget {{ border: none; font-size: 13px; color: {texto}; outline: 0; }}
            QTreeWidget::item {{ height: 22px; }}
            QTreeWidget::item:hover {{ background: {tint(fondo, 4)}; color: {texto}; }}
            QTreeWidget::item:selected {{ background: {colors["selection_bg"]}; color: {texto}; }}
            QPushButton {{
                background-color: {boton}; color: {texto}; border: none;
                border-radius: 2px; padding: 4px 8px; font-size: 13px;
            }}
            QPushButton:hover {{ background-color: {tint(boton, 10)}; }}
            QPushButton#guardarSalida {{ background-color: {ACCENT}; color: #ffffff; }}
            QPushButton#guardarSalida:hover {{ background-color: {ACCENT_HOVER}; }}
        """)

    def mostrar(self, salida: Salida, avisos: List[str]) -> None:
        self.arbol.clear()
        iconos = IconosDelExplorador()
        carpetas: Dict[str, QTreeWidgetItem] = {}

        def colgar(padre, nombre, icono):
            item = QTreeWidgetItem([nombre])
            item.setIcon(0, icono)
            if padre is None:
                self.arbol.addTopLevelItem(item)
            else:
                padre.addChild(item)
            return item

        raiz = colgar(None, salida.carpeta, iconos.carpeta_abierta) if salida.es_proyecto else None
        # primero el módulo principal, luego las carpetas y al final lo auxiliar
        orden = sorted(salida.archivos, key=lambda r: (
            r != salida.principal, r.endswith(_AUXILIARES), r.lower()))
        for relativa in orden:
            *partes, nombre = relativa.split("/")
            padre = raiz
            for n in range(len(partes)):
                clave = "/".join(partes[:n + 1])
                if clave not in carpetas:
                    carpetas[clave] = colgar(padre, partes[n], iconos.carpeta_abierta)
                padre = carpetas[clave]
            item = colgar(padre, nombre, icono_para_archivo(nombre))
            item.setData(0, Qt.ItemDataRole.UserRole, relativa)
        self.arbol.expandAll()
        self.avisos.setText("\n".join(f"AVISO: {a}" for a in avisos[:3]))
        self.avisos.setVisible(bool(avisos))
        self.show()

    def _elegido(self, item, _columna=0):
        relativa = item.data(0, Qt.ItemDataRole.UserRole)
        if relativa:
            self.abrir.emit(relativa)


class VistaTranspilador:
    """La parte de ``MainWindow`` que maneja la traducción pendiente."""

    def _crear_panel_salida(self) -> None:
        self._traduccion: Optional[TraduccionPendiente] = None
        self.panel_salida = PanelSalida()
        self.panel_salida.abrir.connect(self._abrir_generado)
        self.panel_salida.guardar.connect(self.guardar_traduccion)
        self.panel_salida.descartar.connect(self.descartar_traduccion)
        self.explorer.agregar_seccion(self.panel_salida)
        self.panel_salida.hide()

    @staticmethod
    def _es_generado(editor) -> bool:
        return editor is not None and editor.property("generado") is not None

    # ------------------------------------------------------------ transpilar
    def transpilar_actual(self, motor: str) -> None:
        editor = self._current_editor()
        if self._es_generado(editor):
            ruta = self._traduccion.entrada      # volver a transpilar el mismo
        else:
            ruta = editor.property("file_path") if editor is not None else None
        if not ruta or not ruta.lower().endswith(".java"):
            QMessageBox.information(
                self, "Transpilador",
                "Abre en el explorador el archivo .java que quieres transpilar "
                "(en un proyecto, el que tiene el método main) y presiona F5.")
            return

        _, clase_traductor, normalizar = MOTORES[motor]
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            proyecto = Proyecto(ruta, self._leer_archivo, normalizar)
            traductor = clase_traductor()
            entrada = proyecto.entrada
            revision = traductor(proyecto.fuente_revision(entrada), proyecto.tipos)
            if revision.aceptada:
                salida, errores = proyecto.generar(traductor), proyecto.errores
            else:
                salida = None
                errores = [ErrorProyecto(entrada, *e) for e in
                           revision.errores or [(0, 0, "no se pudo analizar")]]
                errores += proyecto.errores
            fallo = None
        except (OSError, UnicodeError, ErrorFlexBison) as error:
            fallo = str(error)
        except Exception as error:  # que un error del análisis no tumbe la aplicación
            fallo = f"{type(error).__name__}: {error}"
        finally:
            QApplication.restoreOverrideCursor()

        if fallo is not None:
            QMessageBox.critical(self, "No se pudo transpilar", fallo)
            return
        if salida is None:
            self._mostrar_errores_de_traduccion(errores)
            return
        for archivo in proyecto.archivos:
            pestana = self._pestana_de(archivo)
            if pestana is not None:
                pestana.set_diagnostics([])
        # la anterior solo se pregunta si le hiciste cambios: sin ellos se regenera
        if self._traduccion is not None and self._traduccion.editada:
            if not self._resolver_traduccion(
                    "Editaste la traducción anterior. ¿Guardarla antes de reemplazarla?"):
                return
        self._quitar_traduccion()
        self._traduccion = TraduccionPendiente(entrada, salida)
        self.panel_salida.mostrar(salida, proyecto.avisos)
        self.explorer.show()
        self._abrir_generado(salida.principal)
        self._al_cambiar_traduccion()

    def _mostrar_errores_de_traduccion(self, errores: List[ErrorProyecto]) -> None:
        primero = None
        for ruta in list(dict.fromkeys(e.ruta for e in errores))[:5]:
            if self._pestana_de(ruta) is None:
                self.open_file(ruta)
            pestana = self._pestana_de(ruta)
            if pestana is None:
                continue
            pestana.set_diagnostics(
                Diagnostico(e.linea, e.columna, e.mensaje)
                for e in errores if e.ruta == ruta and e.linea)
            primero = primero or pestana
        if primero is not None:
            self.tabs.setCurrentWidget(primero)
        detalle = "\n".join(str(e)[:160] for e in errores[:8])
        if len(errores) > 8:
            detalle += f"\n… y {len(errores) - 8} más"
        QMessageBox.warning(self, "No se pudo transpilar", detalle)

    # ------------------------------------------------------------ revisión
    def _abrir_generado(self, relativa: str) -> None:
        pendiente = self._traduccion
        if pendiente is None:
            return
        editor = pendiente.editores.get(relativa)
        if editor is None:
            editor = CodeEditor()
            editor.usar_python()
            editor.setPlainText(pendiente.salida.archivos[relativa])
            editor.document().setModified(False)
            editor.setProperty("generado", relativa)
            editor.cursorPositionChanged.connect(self._update_status_bar)
            pendiente.editores[relativa] = editor
        if self.tabs.indexOf(editor) < 0:
            editor.apply_colors(self.colors["workspace_bg"], self.colors["text_color"],
                                self.colors["selection_bg"])
            indice = self.tabs.addTab(editor, icono_para_archivo(relativa), f"● {relativa}")
            self.tabs.setTabToolTip(indice, "Generado por el transpilador, sin guardar")
            self._add_close_button(editor)   # cerrar la pestaña no pierde sus cambios
        self.tabs.setCurrentWidget(editor)
        self._update_status_bar()

    # ------------------------------------------------------------ decisión
    def guardar_traduccion(self) -> bool:
        """Pide la carpeta y escribe la traducción; False si no se guardó."""
        pendiente = self._traduccion
        if pendiente is None:
            return True
        inicial = self.settings.get_carpeta_guardado()
        if not inicial or not os.path.isdir(inicial):
            inicial = RESULTADOS if os.path.isdir(RESULTADOS) else os.path.expanduser("~")
        destino = QFileDialog.getExistingDirectory(
            self, "Guardar la traducción en la carpeta…", inicial)
        if not destino:
            return False

        salida = replace(pendiente.salida, archivos={
            r: pendiente.contenido(r) for r in pendiente.salida.archivos})
        rutas = rutas_destino(salida, destino)
        pisados = [ruta for relativa, ruta in rutas.items()
                   if self._se_perderia_algo(ruta, salida.archivos[relativa])]
        if pisados and not self._confirmar_sobrescritura(pisados):
            return False
        try:
            escribir(salida, destino)
        except OSError as error:
            QMessageBox.warning(self, "No se pudo guardar la traducción", str(error))
            return False

        # las pestañas abiertas pasan a ser archivos normales
        for ruta in rutas.values():
            anterior = self._pestana_de(ruta)
            if anterior is not None:
                self._close_tab(self.tabs.indexOf(anterior))
        for relativa, editor in pendiente.editores.items():
            indice = self.tabs.indexOf(editor)
            if indice < 0:
                editor.deleteLater()
                continue
            ruta = rutas[relativa]
            editor.setProperty("generado", None)
            editor.setProperty("file_path", ruta)
            editor.document().setModified(False)
            self.tabs.setTabText(indice, os.path.basename(ruta))
            self.tabs.setTabToolTip(indice, ruta)
        self._traduccion = None
        self.panel_salida.hide()
        self._update_status_bar()
        self.settings.set_carpeta_guardado(destino)
        self.statusBar().showMessage(f"Traducción guardada en {rutas[salida.principal]}", 10000)
        self._al_cambiar_traduccion()
        return True

    def _se_perderia_algo(self, ruta: str, contenido: str) -> bool:
        pestana = self._pestana_de(ruta)
        if pestana is not None and pestana.document().isModified():
            return True
        if not os.path.exists(ruta):
            return False
        try:
            with open(ruta, "rb") as archivo:
                return archivo.read() != contenido.encode("utf-8")
        except OSError:
            return True

    def _confirmar_sobrescritura(self, rutas: List[str]) -> bool:
        lista = "\n".join(rutas[:10])
        if len(rutas) > 10:
            lista += f"\n… y {len(rutas) - 10} más"
        botones = QMessageBox.StandardButton
        return QMessageBox.question(
            self, "Archivos existentes",
            f"Estos archivos ya existen con otro contenido:\n\n{lista}\n\n¿Sobrescribirlos?",
            botones.Yes | botones.No, botones.No) == botones.Yes

    def descartar_traduccion(self) -> None:
        pendiente = self._traduccion
        if pendiente is None:
            return
        botones = QMessageBox.StandardButton
        if pendiente.editada and QMessageBox.question(
                self, "Descartar traducción",
                "Hiciste cambios en el Python generado. ¿Descartarlos?",
                botones.Yes | botones.No, botones.No) != botones.Yes:
            return
        self._quitar_traduccion()
        origen = self._pestana_de(pendiente.entrada)
        if origen is not None:
            self.tabs.setCurrentWidget(origen)

    def _resolver_traduccion(self, pregunta: str) -> bool:
        """Pregunta qué hacer con la traducción sin guardar; False si se cancela.
        Si se elige descartar, quitarla queda a cargo de quien llama."""
        if self._traduccion is None:
            return True
        botones = QMessageBox.StandardButton
        respuesta = QMessageBox.question(
            self, "Traducción sin guardar", pregunta,
            botones.Save | botones.Discard | botones.Cancel, botones.Save)
        if respuesta == botones.Save:
            return self.guardar_traduccion()
        return respuesta == botones.Discard

    def _quitar_traduccion(self) -> None:
        pendiente, self._traduccion = self._traduccion, None
        if pendiente is not None:
            for editor in pendiente.editores.values():
                indice = self.tabs.indexOf(editor)
                if indice >= 0:
                    self._close_tab(indice)
                editor.deleteLater()
        self.panel_salida.hide()
        self._al_cambiar_traduccion()
