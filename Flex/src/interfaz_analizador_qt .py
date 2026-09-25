
import os
import re
import sys
import subprocess

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QPlainTextEdit, QTabWidget, QTableWidget,
    QTableWidgetItem, QLabel, QFileDialog, QMessageBox, QDialog,
    QHeaderView,
)

NOMBRE_LEXYY = "lex.yy.c"
NOMBRE_L = "lexer.l"          # nombre fijo del analizador léxico de este proyecto


def carpeta_del_script():
    """Carpeta donde vive este archivo .py (o el .exe empaquetado)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


class VentanaResultados(QDialog):
    """Ventana con 3 pestañas: tira de tokens, tabla de símbolos y
    tabla de errores."""

    def __init__(self, ruta_tokens, ruta_simbolos, ruta_errores, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Resultados del análisis léxico")
        self.resize(900, 550)

        layout = QVBoxLayout(self)
        pestanas = QTabWidget()
        layout.addWidget(pestanas)

        pestanas.addTab(
            self._crear_tabla(ruta_tokens, ["No línea", "Columna", "Lexema", "Token"], saltar_lineas=0),
            "Tira de tokens"
        )
        pestanas.addTab(
            self._crear_tabla(ruta_simbolos, ["Lexema", "Primera línea", "Cantidad"], saltar_lineas=1),
            "Tabla de símbolos"
        )
        pestanas.addTab(
            self._crear_tabla(ruta_errores, ["No línea", "Columna", "Descripción"], saltar_lineas=0),
            "Tabla de errores"
        )

    def _crear_tabla(self, ruta_archivo, columnas, saltar_lineas):
        contenedor = QWidget()
        v = QVBoxLayout(contenedor)

        filas = self._leer_filas(ruta_archivo, len(columnas), saltar_lineas)

        tabla = QTableWidget(len(filas), len(columnas))
        tabla.setHorizontalHeaderLabels(columnas)
        tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tabla.setAlternatingRowColors(True)
        tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        for fila_idx, fila in enumerate(filas):
            for col_idx, valor in enumerate(fila):
                tabla.setItem(fila_idx, col_idx, QTableWidgetItem(valor))

        v.addWidget(tabla)
        v.addWidget(QLabel(f"{len(filas)} registro(s)"))
        return contenedor

    @staticmethod
    def _leer_filas(ruta_archivo, num_columnas, saltar_lineas):
        """Lee un archivo de salida (formato de columnas alineadas con
        espacios, tal como lo escribe el programa en C generado por
        flex) y regresa una lista de tuplas."""
        filas = []
        if not os.path.exists(ruta_archivo):
            return filas
        with open(ruta_archivo, "r", encoding="utf-8", errors="replace") as f:
            lineas = f.readlines()

        # La primera línea siempre es el encabezado (y, para la tabla
        # de símbolos, hay una línea extra de título antes del encabezado)
        lineas = lineas[1 + saltar_lineas:]

        for linea in lineas:
            linea = linea.rstrip("\n").rstrip("\r")
            if not linea.strip():
                continue
            partes = re.split(r"\s{2,}", linea.strip())
            if len(partes) < num_columnas:
                partes += [""] * (num_columnas - len(partes))
            elif len(partes) > num_columnas:
                partes = partes[:num_columnas - 1] + [" ".join(partes[num_columnas - 1:])]
            filas.append(tuple(partes))
        return filas


class AnalizadorLexicoApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Analizador Léxico - Java (Flex)")
        self.resize(850, 600)

        self.ruta_flex = None       # se resuelve solo, apuntando a lexer.l
        self.ruta_fuente = None     # el .java que el usuario elija
        self.compilado_ok = False

        self._construir_menu()
        self._construir_ui()

        # Carga y compila lexer.l en segundo plano, sin que el usuario
        # tenga que hacer nada.
        QTimer.singleShot(150, self.preparar_analizador)

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _construir_menu(self):
        barra = self.menuBar()
        menu_archivo = barra.addMenu("Archivo")

        accion_fuente = QAction("Abrir archivo fuente a analizar", self)
        accion_fuente.triggered.connect(self.abrir_archivo_fuente)
        menu_archivo.addAction(accion_fuente)

        menu_archivo.addSeparator()
        accion_salir = QAction("Salir", self)
        accion_salir.triggered.connect(self.close)
        menu_archivo.addAction(accion_salir)

        # Opción avanzada, oculta del flujo normal: por si el .l cambia
        # y se necesita recompilar manualmente.
        menu_avanzado = barra.addMenu("Avanzado")
        accion_recompilar = QAction("Recompilar lexer.l", self)
        accion_recompilar.triggered.connect(lambda: self.preparar_analizador(mostrar_exito=True))
        menu_avanzado.addAction(accion_recompilar)

    def _construir_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)

        # --- Estado del analizador (arriba, informativo) ---
        self.etiqueta_estado = QLabel("Preparando analizador léxico...")
        self.etiqueta_estado.setStyleSheet("color: gray; font-weight: bold;")
        layout.addWidget(self.etiqueta_estado)

        # --- Botones principales ---
        marco_botones = QHBoxLayout()
        self.boton_fuente = QPushButton("📄 Abrir archivo fuente a analizar")
        self.boton_fuente.clicked.connect(self.abrir_archivo_fuente)
        self.boton_ejecutar = QPushButton("▶ Ejecutar analizador léxico")
        self.boton_ejecutar.clicked.connect(self.ejecutar_analizador)
        self.boton_ejecutar.setEnabled(False)

        marco_botones.addWidget(self.boton_fuente)
        marco_botones.addWidget(self.boton_ejecutar)
        layout.addLayout(marco_botones)

        # --- Vista del archivo fuente cargado ---
        layout.addWidget(QLabel("Archivo fuente a analizar:"))
        fuente_mono = QFont("Consolas", 10)
        if not fuente_mono.exactMatch():
            fuente_mono = QFont("Courier New", 10)
        self.texto_fuente = QPlainTextEdit()
        self.texto_fuente.setFont(fuente_mono)
        self.texto_fuente.setPlaceholderText("Aquí se mostrará el archivo .java que abras...")
        layout.addWidget(self.texto_fuente, stretch=3)

        # --- Consola de mensajes ---
        layout.addWidget(QLabel("Mensajes:"))
        self.consola = QPlainTextEdit()
        self.consola.setReadOnly(True)
        self.consola.setFont(QFont("Consolas", 9))
        self.consola.setStyleSheet("color: #0a5;")
        self.consola.setMaximumHeight(130)
        layout.addWidget(self.consola, stretch=1)

    def log(self, texto):
        self.consola.appendPlainText(texto)

    # ------------------------------------------------------------------
    # 0) Preparar (cargar + compilar) el lexer.l fijo del proyecto
    # ------------------------------------------------------------------
    def preparar_analizador(self, mostrar_exito=False):
        ruta = os.path.join(carpeta_del_script(), NOMBRE_L)

        if not os.path.exists(ruta):
            self.etiqueta_estado.setText(f"⚠ No se encontró '{NOMBRE_L}' en esta carpeta")
            self.etiqueta_estado.setStyleSheet("color: red; font-weight: bold;")
            self.log(f"[ERROR] No se encontró '{NOMBRE_L}' junto a la interfaz. "
                      f"Colócalo en: {carpeta_del_script()}")
            return

        self.ruta_flex = ruta
        self.etiqueta_estado.setText("Compilando analizador léxico...")
        self.etiqueta_estado.setStyleSheet("color: gray; font-weight: bold;")
        self.log(f"[OK] lexer.l encontrado: {ruta}")

        directorio = os.path.dirname(ruta)

        resultado_flex = subprocess.run(
            ["flex", os.path.basename(ruta)], cwd=directorio,
            capture_output=True, text=True
        )
        if resultado_flex.stdout:
            self.log(resultado_flex.stdout)
        if resultado_flex.returncode != 0:
            self._fallo_compilacion("flex", resultado_flex.stderr)
            return

        nombre_exe = "analizador.exe" if os.name == "nt" else "analizador"
        resultado_gcc = subprocess.run(
            ["gcc", "-o", nombre_exe, NOMBRE_LEXYY], cwd=directorio,
            capture_output=True, text=True
        )
        if resultado_gcc.stdout:
            self.log(resultado_gcc.stdout)
        if resultado_gcc.returncode != 0:
            self._fallo_compilacion("gcc", resultado_gcc.stderr)
            return

        self.compilado_ok = True
        self.etiqueta_estado.setText("✓ Analizador léxico listo — abre un archivo fuente para analizar")
        self.etiqueta_estado.setStyleSheet("color: green; font-weight: bold;")
        self.log("[OK] Compilación exitosa. Ya puedes abrir un archivo fuente.")
        self._actualizar_boton_ejecutar()

        if mostrar_exito:
            QMessageBox.information(self, "Compilación", "Compilación exitosa")

    def _fallo_compilacion(self, herramienta, mensaje_error):
        self.compilado_ok = False
        self.etiqueta_estado.setText(f"⚠ Error al compilar ({herramienta})")
        self.etiqueta_estado.setStyleSheet("color: red; font-weight: bold;")
        self.log(mensaje_error)
        QMessageBox.critical(self, f"Error de compilación ({herramienta})",
                              mensaje_error or f"Error desconocido al ejecutar {herramienta}")

    # ------------------------------------------------------------------
    # 1) Abrir archivo fuente a analizar
    # ------------------------------------------------------------------
    def abrir_archivo_fuente(self):
        carpeta_tests = os.path.join(carpeta_del_script(), "tests")
        carpeta_inicial = carpeta_tests if os.path.isdir(carpeta_tests) else carpeta_del_script()

        ruta, _ = QFileDialog.getOpenFileName(
            self, "Selecciona el archivo fuente a analizar", carpeta_inicial,
            "Java (*.java);;Todos los archivos (*)"
        )
        if not ruta:
            return
        self.ruta_fuente = ruta
        with open(ruta, "r", encoding="utf-8", errors="replace") as f:
            contenido = f.read()
        self.texto_fuente.setPlainText(contenido)
        self.log(f"[OK] Archivo fuente cargado: {ruta}")
        self._actualizar_boton_ejecutar()

    def _actualizar_boton_ejecutar(self):
        self.boton_ejecutar.setEnabled(bool(self.compilado_ok and self.ruta_fuente))

    # ------------------------------------------------------------------
    # 2) Ejecutar analizador léxico
    # ------------------------------------------------------------------
    def ejecutar_analizador(self):
        if not self.compilado_ok:
            QMessageBox.warning(self, "Analizador no listo",
                                 "El analizador léxico aún no está compilado correctamente.")
            return
        if not self.ruta_fuente:
            QMessageBox.warning(self, "Falta archivo", "Primero abre un archivo fuente a analizar")
            return

        directorio = os.path.dirname(self.ruta_flex)
        nombre_exe = "analizador.exe" if os.name == "nt" else "analizador"
        ruta_exe = os.path.join(directorio, nombre_exe)

        self.log(f"\n--- Ejecutando análisis léxico sobre {os.path.basename(self.ruta_fuente)} ---")

        resultado = subprocess.run(
            [ruta_exe, os.path.abspath(self.ruta_fuente)],
            cwd=directorio, capture_output=True, text=True
        )
        if resultado.stdout:
            self.log(resultado.stdout)
        if resultado.returncode != 0:
            self.log(resultado.stderr)
            QMessageBox.critical(self, "Error de ejecución",
                                  resultado.stderr or "El analizador terminó con error")
            return

        ruta_tokens = os.path.join(directorio, "tokens.txt")
        ruta_errores = os.path.join(directorio, "errores.txt")
        ruta_simbolos = os.path.join(directorio, "tabla_simbolos.txt")

        self.log("[OK] Análisis léxico terminado. Abriendo resultados...")

        ventana = VentanaResultados(ruta_tokens, ruta_simbolos, ruta_errores, parent=self)
        ventana.exec()


def main():
    app = QApplication([])
    ventana = AnalizadorLexicoApp()
    ventana.show()
    app.exec()


if __name__ == "__main__":
    main()
