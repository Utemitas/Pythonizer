"""
Diálogo que solicita las entradas del algoritmo elegido.

Por cada entrada del algoritmo (programa fuente, gramática, acciones) muestra
una lista con los archivos de la carpeta de pruebas de ese algoritmo, más las
pestañas abiertas que tengan la extensión correcta, y un botón "Examinar…"
que abre el selector de archivos en esa misma carpeta.

En el análisis semántico, al elegir la gramática, las acciones o el programa
se completan los otros dos con los archivos relacionados (G1 / AccionesG1 / P1G1).
"""

import os
from typing import Callable, Dict, Iterable, Optional

from PyQt6.QtCore import QThread
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGridLayout,
    QLabel, QMessageBox, QPushButton, QSpacerItem, QVBoxLayout,
)

from infraestructura.comun.flex_bison import ErrorFlexBison
from aplicacion.fase3_semantico.archivos_prueba import ArchivosPrueba, clasificar, _orden_natural
from presentacion.comun import escala
from aplicacion.catalogo import Algoritmo, Entrada, Fase
from rutas import TESTS
from presentacion.comun.settings import ACCENT, MUTED_TEXT


def _misma_ruta(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _acepta(entrada: Entrada, ruta: str) -> bool:
    if not ruta.lower().endswith(entrada.extensiones):
        return False
    if entrada.rol is None:
        return True
    rol = clasificar(ruta)
    return rol is None or rol[0] == entrada.rol


class _CompilacionWorker(QThread):
    def __init__(self, compilacion: Callable[[], str], parent=None):
        super().__init__(parent)
        self._compilacion = compilacion
        self.ejecutable = ""
        self.error = ""

    def run(self) -> None:
        try:
            self.ejecutable = self._compilacion()
        except Exception as error:
            self.error = str(error) or f"{type(error).__name__}: error desconocido"


class EntradasDialog(QDialog):
    def __init__(self, parent, fase: Fase, algoritmo: Algoritmo,
                 abiertas: Iterable[str] = (), actual: Optional[str] = None,
                 abrir_archivo: Optional[Callable[[str], None]] = None,
                 compilar_archivos: Optional[
                     Callable[[Algoritmo, Dict[str, str]], Callable[[], str]]
                 ] = None):
        super().__init__(parent)
        self.algoritmo = algoritmo
        self.carpeta = algoritmo.carpeta_abs
        self._abrir_archivo = abrir_archivo
        self._compilar_archivos = compilar_archivos
        self._ejecutable_compilado = ""
        self._worker: Optional[_CompilacionWorker] = None
        self._boton_compilar: Optional[QPushButton] = None
        if not os.path.isdir(self.carpeta):
            self.carpeta = TESTS
        self._abiertas = [r for r in abiertas if r]
        self._combos: Dict[str, QComboBox] = {}
        self._enlazando = False

        self.setWindowTitle(f"{algoritmo.nombre} — entradas")
        escala.estilo(self, f"""
            QLabel#fase {{ color: {MUTED_TEXT}; font-size: 11px; }}
            QLabel#titulo {{ font-size: 16px; font-weight: 600; }}
            QLabel#descripcion {{ color: {MUTED_TEXT}; }}
            QComboBox {{
                border: 1px solid #cecece; border-radius: 2px; padding: 3px 6px;
                min-height: 20px; font-size: 13px;
            }}
            QComboBox:focus {{ border: 1px solid {ACCENT}; }}
        """)

        layout = QVBoxLayout(self)

        lbl_fase = QLabel(fase.titulo.upper())
        lbl_fase.setObjectName("fase")
        layout.addWidget(lbl_fase)

        lbl_titulo = QLabel(algoritmo.nombre)
        lbl_titulo.setObjectName("titulo")
        layout.addWidget(lbl_titulo)

        lbl_desc = QLabel(algoritmo.descripcion)
        lbl_desc.setObjectName("descripcion")
        lbl_desc.setWordWrap(True)
        layout.addWidget(lbl_desc)
        separador = QSpacerItem(0, 0)
        layout.addSpacerItem(separador)

        grid = QGridLayout()
        grid.setColumnStretch(1, 1)
        for fila, entrada in enumerate(algoritmo.entradas):
            grid.addWidget(QLabel(entrada.etiqueta), fila, 0)
            combo = QComboBox()
            combo.setMinimumContentsLength(30)
            self._combos[entrada.clave] = combo
            self._llenar(entrada, combo)
            combo.currentIndexChanged.connect(lambda _, e=entrada: self._enlazar(e))
            grid.addWidget(combo, fila, 1)
            boton = QPushButton("Examinar…")
            boton.setAutoDefault(False)
            boton.clicked.connect(lambda _, e=entrada: self._examinar(e))
            grid.addWidget(boton, fila, 2)
            abrir = QPushButton("Abrir")
            abrir.setAutoDefault(False)
            abrir.setEnabled(bool(combo.currentData()))
            combo.currentIndexChanged.connect(
                lambda _, b=abrir, c=combo: b.setEnabled(bool(c.currentData()))
            )
            abrir.clicked.connect(lambda _, e=entrada: self._abrir(e))
            grid.addWidget(abrir, fila, 3)
        layout.addLayout(grid)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._botones = botones
        self._boton_ejecutar = botones.button(QDialogButtonBox.StandardButton.Ok)
        self._boton_ejecutar.setText("Ejecutar")
        self._boton_ejecutar.setDefault(True)
        if algoritmo.compilacion:
            compilar = QPushButton("Compilar")
            compilar.setAutoDefault(False)
            compilar.clicked.connect(self._compilar)
            botones.addButton(compilar, QDialogButtonBox.ButtonRole.ActionRole)
            self._boton_compilar = compilar
            for clave, combo in self._combos.items():
                if clave in ("lexer", "parser"):
                    combo.currentIndexChanged.connect(self._invalidar_compilacion)
        botones.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        botones.accepted.connect(self._aceptar)
        botones.rejected.connect(self.reject)
        layout.addWidget(botones)

        def medidas():
            self.setMinimumWidth(escala.px(560))
            layout.setSpacing(escala.px(6))
            separador.changeSize(0, escala.px(8))
            grid.setHorizontalSpacing(escala.px(8))
            grid.setVerticalSpacing(escala.px(8))
            layout.invalidate()

        escala.seguir(self, medidas)

        self._preseleccionar(actual)

    # ------------------------------------------------------------------ #
    # lista de archivos de cada entrada

    def _llenar(self, entrada: Entrada, combo: QComboBox) -> None:
        predeterminado = entrada.archivo_predeterminado
        if predeterminado and os.path.isfile(predeterminado):
            combo.addItem(os.path.basename(predeterminado), predeterminado)
        try:
            nombres = sorted(os.listdir(self.carpeta), key=_orden_natural)
        except OSError:
            nombres = []
        for nombre in nombres:
            ruta = os.path.join(self.carpeta, nombre)
            if os.path.isfile(ruta) and _acepta(entrada, ruta):
                combo.addItem(nombre, ruta)
        # pestañas abiertas de otras carpetas, al final
        for ruta in self._abiertas:
            if _acepta(entrada, ruta) and self._indice(combo, ruta) < 0:
                combo.addItem(f"{os.path.basename(ruta)}  (pestaña abierta)", ruta)

    @staticmethod
    def _indice(combo: QComboBox, ruta: str) -> int:
        for i in range(combo.count()):
            if _misma_ruta(combo.itemData(i), ruta):
                return i
        return -1

    def _seleccionar(self, clave: str, ruta: str) -> None:
        combo = self._combos.get(clave)
        if combo is None or not ruta:
            return
        i = self._indice(combo, ruta)
        if i < 0:
            combo.addItem(os.path.basename(ruta), ruta)
            i = combo.count() - 1
        combo.setCurrentIndex(i)

    def _preseleccionar(self, actual: Optional[str]) -> None:
        """La pestaña actual se preselecciona si es de la carpeta del algoritmo
        y sirve como alguna entrada; si no, queda el primer archivo de esa
        carpeta (la pestaña sigue disponible al final de la lista)."""
        if not actual or not _misma_ruta(os.path.dirname(actual), self.carpeta):
            self._enlazar(self.algoritmo.entradas[0])
            return
        for entrada in self.algoritmo.entradas:
            if _acepta(entrada, actual):
                self._seleccionar(entrada.clave, actual)
                self._enlazar(entrada)
                return
        self._enlazar(self.algoritmo.entradas[0])

    def _enlazar(self, origen: Entrada) -> None:
        """Análisis semántico: completa gramática / acciones / programa con
        los archivos relacionados del que se acaba de elegir."""
        if self._enlazando or "acciones" not in self._combos:
            return
        ruta = self._combos[origen.clave].currentData()
        archivos = ArchivosPrueba.desde_ruta(ruta) if ruta else None
        if archivos is None:
            return
        self._enlazando = True
        try:
            if origen.clave != "gramatica" and archivos.gramatica:
                self._seleccionar("gramatica", archivos.gramatica)
            if origen.clave != "acciones" and archivos.acciones:
                self._seleccionar("acciones", archivos.acciones)
            if origen.clave != "programa" and archivos.programas:
                actual = self._combos["programa"].currentData() or ""
                if not any(_misma_ruta(actual, p) for p in archivos.programas):
                    self._seleccionar("programa", archivos.programas[0])
        finally:
            self._enlazando = False

    def _examinar(self, entrada: Entrada) -> None:
        combo = self._combos[entrada.clave]
        inicio = combo.currentData() or self.carpeta
        patrones = " ".join(f"*{ext}" for ext in entrada.extensiones)
        ruta, _ = QFileDialog.getOpenFileName(
            self, entrada.etiqueta, inicio,
            f"{entrada.etiqueta} ({patrones});;Todos los archivos (*)")
        if ruta:
            self._seleccionar(entrada.clave, ruta)

    def _abrir(self, entrada: Entrada) -> None:
        ruta = self._combos[entrada.clave].currentData()
        if ruta and self._abrir_archivo is not None:
            self._abrir_archivo(ruta)
            if not self.algoritmo.compilacion:
                self.reject()

    # ------------------------------------------------------------------ #

    def _invalidar_compilacion(self, _indice: int) -> None:
        self._ejecutable_compilado = ""

    def _compilar(self) -> None:
        if self._compilar_archivos is None:
            QMessageBox.critical(self, "Error de compilación", "No se configuró el compilador.")
            return
        if self.compilando:
            return
        faltan = [
            entrada.etiqueta for entrada in self.algoritmo.entradas
            if entrada.clave in ("lexer", "parser")
            and not self._combos[entrada.clave].currentData()
        ]
        if faltan:
            QMessageBox.warning(self, "Faltan archivos", "Elige: " + ", ".join(faltan))
            return
        try:
            compilacion = self._compilar_archivos(self.algoritmo, self.rutas())
        except ErrorFlexBison as error:
            self._ejecutable_compilado = ""
            QMessageBox.critical(self, "Compilación fallida", str(error))
            return
        except OSError as error:
            self._ejecutable_compilado = ""
            QMessageBox.critical(self, "Compilación fallida", str(error))
            return

        self._boton_compilar.setEnabled(False)
        self._boton_compilar.setText("Compilando…")
        self._boton_ejecutar.setEnabled(False)
        self._botones.button(QDialogButtonBox.StandardButton.Cancel).setEnabled(False)
        for combo in self._combos.values():
            combo.setEnabled(False)
        self._worker = _CompilacionWorker(compilacion, self)
        self._worker.finished.connect(self._compilacion_terminada)
        self._worker.start()

    @property
    def compilando(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def _compilacion_terminada(self) -> None:
        worker = self._worker
        if worker is None:
            return
        self._worker = None
        worker.deleteLater()
        self._boton_compilar.setEnabled(True)
        self._boton_compilar.setText("Compilar")
        self._boton_ejecutar.setEnabled(True)
        self._botones.button(QDialogButtonBox.StandardButton.Cancel).setEnabled(True)
        for combo in self._combos.values():
            combo.setEnabled(True)
        if worker.error:
            self._ejecutable_compilado = ""
            QMessageBox.critical(self, "Compilación fallida", worker.error)
            return

        self._ejecutable_compilado = worker.ejecutable
        QMessageBox.information(
            self,
            "Compilación exitosa",
            "La compilación terminó correctamente. Ahora puedes elegir el archivo "
            "Java y presionar Ejecutar.",
        )

    def reject(self) -> None:
        if not self.compilando:
            super().reject()

    def closeEvent(self, event) -> None:
        if self.compilando:
            event.ignore()
            return
        super().closeEvent(event)

    def _aceptar(self) -> None:
        faltan = [e.etiqueta for e in self.algoritmo.entradas
                  if not self._combos[e.clave].currentData()]
        if faltan:
            QMessageBox.warning(self, "Faltan entradas",
                                "Elige: " + ", ".join(faltan))
            return
        if self.algoritmo.compilacion and not self._ejecutable_compilado:
            QMessageBox.warning(
                self, "Falta compilar", "Presiona Compilar antes de ejecutar el análisis."
            )
            return
        self.accept()

    def rutas(self) -> Dict[str, str]:
        rutas = {clave: combo.currentData() for clave, combo in self._combos.items()}
        if self._ejecutable_compilado:
            rutas["ejecutable"] = self._ejecutable_compilado
        return rutas
