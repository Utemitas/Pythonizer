
import os
import re
import subprocess

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont, QColor
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QPlainTextEdit, QTabWidget, QTableWidget,
    QTableWidgetItem, QLabel, QFileDialog, QMessageBox, QDialog,
    QHeaderView,
)

NOMBRE_LEXYY = "lex.yy.c"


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
        self.setWindowTitle("Analizador Léxico en Flex - Compiladores")
        self.resize(1000, 650)

        self.ruta_flex = None
        self.ruta_fuente = None

        self._construir_menu()
        self._construir_ui()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _construir_menu(self):
        barra = self.menuBar()

        menu_archivo = barra.addMenu("Archivo")
        accion_flex = QAction("Abrir archivo flex (.l)", self)
        accion_flex.triggered.connect(self.abrir_archivo_flex)
        menu_archivo.addAction(accion_flex)

        accion_fuente = QAction("Abrir archivo fuente a analizar", self)
        accion_fuente.triggered.connect(self.abrir_archivo_fuente)
        menu_archivo.addAction(accion_fuente)

        menu_archivo.addSeparator()
        accion_salir = QAction("Salir", self)
        accion_salir.triggered.connect(self.close)
        menu_archivo.addAction(accion_salir)

        menu_proceso = barra.addMenu("Proceso")
        accion_compilar = QAction("Compilar", self)
        accion_compilar.triggered.connect(self.compilar)
        menu_proceso.addAction(accion_compilar)

        accion_ejecutar = QAction("Ejecutar analizador léxico", self)
        accion_ejecutar.triggered.connect(self.ejecutar_analizador)
        menu_proceso.addAction(accion_ejecutar)

    def _construir_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- Barra de botones ---
        marco_botones = QHBoxLayout()
        boton_flex = QPushButton("📂 Abrir archivo flex (.l)")
        boton_flex.clicked.connect(self.abrir_archivo_flex)
        boton_compilar = QPushButton("⚙ Compilar")
        boton_compilar.clicked.connect(self.compilar)
        boton_fuente = QPushButton("📄 Abrir archivo fuente a analizar")
        boton_fuente.clicked.connect(self.abrir_archivo_fuente)
        boton_ejecutar = QPushButton("▶ Ejecutar analizador léxico")
        boton_ejecutar.clicked.connect(self.ejecutar_analizador)

        for b in (boton_flex, boton_compilar, boton_fuente, boton_ejecutar):
            marco_botones.addWidget(b)

        self.etiqueta_estado = QLabel("Ningún archivo cargado")
        self.etiqueta_estado.setStyleSheet("color: gray;")
        marco_botones.addStretch()
        marco_botones.addWidget(self.etiqueta_estado)
        layout.addLayout(marco_botones)

        # --- Pestañas con el código fuente ---
        fuente_mono = QFont("Consolas", 10)
        if not fuente_mono.exactMatch():
            fuente_mono = QFont("Courier New", 10)

        self.pestanas = QTabWidget()
        self.texto_flex = QPlainTextEdit()
        self.texto_flex.setFont(fuente_mono)
        self.texto_fuente = QPlainTextEdit()
        self.texto_fuente.setFont(fuente_mono)
        self.pestanas.addTab(self.texto_flex, "Programa fuente Flex (.l)")
        self.pestanas.addTab(self.texto_fuente, "Archivo fuente a analizar")
        layout.addWidget(self.pestanas, stretch=3)

        # --- Consola de mensajes ---
        layout.addWidget(QLabel("Mensajes / Log de compilación"))
        self.consola = QPlainTextEdit()
        self.consola.setReadOnly(True)
        self.consola.setFont(QFont("Consolas", 9))
        self.consola.setStyleSheet("color: #0a5;")
        self.consola.setMaximumHeight(150)
        layout.addWidget(self.consola, stretch=1)

    def log(self, texto):
        self.consola.appendPlainText(texto)

    # ------------------------------------------------------------------
    # 1) Abrir archivo flex
    # ------------------------------------------------------------------
    def abrir_archivo_flex(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Selecciona el programa fuente de Flex", "",
            "Archivos Flex (*.l);;Todos los archivos (*)"
        )
        if not ruta:
            return
        self.ruta_flex = ruta
        with open(ruta, "r", encoding="utf-8", errors="replace") as f:
            contenido = f.read()
        self.texto_flex.setPlainText(contenido)
        self.pestanas.setCurrentWidget(self.texto_flex)
        self.etiqueta_estado.setText(f"Flex: {os.path.basename(ruta)}")
        self.etiqueta_estado.setStyleSheet("color: black;")
        self.log(f"[OK] Archivo flex cargado: {ruta}")

    # ------------------------------------------------------------------
    # 2) Compilar (flex + gcc)
    # ------------------------------------------------------------------
    def compilar(self):
        if not self.ruta_flex:
            QMessageBox.warning(self, "Falta archivo", "Primero abre un archivo flex (.l)")
            return

        directorio = os.path.dirname(self.ruta_flex) or "."
        nombre_l = os.path.basename(self.ruta_flex)

        self.log(f"\n--- Compilando {nombre_l} ---")

        # Paso 1: flex archivo.l  ->  genera lex.yy.c
        resultado_flex = subprocess.run(
            ["flex", nombre_l], cwd=directorio,
            capture_output=True, text=True
        )
        if resultado_flex.stdout:
            self.log(resultado_flex.stdout)
        if resultado_flex.returncode != 0:
            self.log(resultado_flex.stderr)
            QMessageBox.critical(self, "Error de compilación (flex)",
                                  resultado_flex.stderr or "Error desconocido al ejecutar flex")
            return

        # Paso 2: gcc -o analizador lex.yy.c
        nombre_exe = "analizador.exe" if os.name == "nt" else "analizador"
        resultado_gcc = subprocess.run(
            ["gcc", "-o", nombre_exe, NOMBRE_LEXYY], cwd=directorio,
            capture_output=True, text=True
        )
        if resultado_gcc.stdout:
            self.log(resultado_gcc.stdout)
        if resultado_gcc.returncode != 0:
            self.log(resultado_gcc.stderr)
            QMessageBox.critical(self, "Error de compilación (gcc)",
                                  resultado_gcc.stderr or "Error desconocido al ejecutar gcc")
            return

        self.log("[OK] Compilación exitosa.")
        QMessageBox.information(self, "Compilación", "Compilación exitosa")

    # ------------------------------------------------------------------
    # 3) Abrir archivo fuente a analizar
    # ------------------------------------------------------------------
    def abrir_archivo_fuente(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self, "Selecciona el archivo fuente a analizar", "",
            "Java (*.java);;Todos los archivos (*)"
        )
        if not ruta:
            return
        self.ruta_fuente = ruta
        with open(ruta, "r", encoding="utf-8", errors="replace") as f:
            contenido = f.read()
        self.texto_fuente.setPlainText(contenido)
        self.pestanas.setCurrentWidget(self.texto_fuente)
        self.log(f"[OK] Archivo fuente cargado: {ruta}")

    # ------------------------------------------------------------------
    # 4) Ejecutar analizador léxico
    # ------------------------------------------------------------------
    def ejecutar_analizador(self):
        if not self.ruta_flex:
            QMessageBox.warning(self, "Falta archivo", "Primero abre y compila un archivo flex (.l)")
            return
        if not self.ruta_fuente:
            QMessageBox.warning(self, "Falta archivo", "Primero abre un archivo fuente a analizar")
            return

        directorio = os.path.dirname(self.ruta_flex) or "."
        nombre_exe = "analizador.exe" if os.name == "nt" else "analizador"
        ruta_exe = os.path.join(directorio, nombre_exe)

        if not os.path.exists(ruta_exe):
            QMessageBox.warning(self, "Falta compilar", "No se encontró el ejecutable. Compila primero.")
            return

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
