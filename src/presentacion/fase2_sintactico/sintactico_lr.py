"""
Ventana (aparte) con la traza del análisis sintáctico LR (AnaSinLR) de un
programa .java con una gramática .txt.

Arriba, el resultado (cadena aceptada o el error sintáctico) y, abajo, una
fila por paso del analizador:
    Paso | Pila          | Entrada         | Acción
    1    | 0             | id * id $       | d5
    2    | 0 id 5        | * id $          | r6: F -> id

Uso:
    analizador = AnaSinLR(tokens, gramatica)
    AnalisisSintacticoWindow(None, analizador, aceptada, mensaje, "P1.java").show()
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView

from presentacion.comun import escala
from presentacion.comun.results_window import ResultsWindow, TablePage
from presentacion.fase2_sintactico.tabla_analisis import _texto_accion, _texto_ir_a


def _simbolos(lista) -> str:
    return " ".join(str(s) for s in lista)


class AnalisisSintacticoWindow(ResultsWindow):
    def __init__(self, parent=None, analizador=None, aceptada: bool = False,
                 mensaje: str = "", programa: str = "", *,
                 errores_lexicos=(), errores_sintacticos=(), colors: dict = None):
        titulo = "Pythonizer — Análisis sintáctico"
        super().__init__(
            parent, title=f"{titulo} — {programa}" if programa else titulo,
            colors=colors, size=(860, 560), min_size=(520, 360),
        )

        self.banner = self.make_banner(self._texto_resultado(aceptada, mensaje, programa), aceptada)

        tabla = analizador.tablaAS if analizador is not None else None
        self.page_tabla = self._crear_pagina_tabla_analisis(tabla)
        self.page_corrida = TablePage(
            ["Paso", "Pila", "Entrada", "Acción"], "El analizador no registró pasos.")
        t = self.page_corrida.table
        t.setWordWrap(False)
        header = t.horizontalHeader()
        for col in range(3):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)

        self.page_errores = TablePage(
            ["Tipo", "Línea", "Columna", "Descripción"],
            "No se encontraron errores.",
        )
        self.page_errores.fill(
            [
                ("Léxico", error.linea, error.columna,
                 f"{error.mensaje}: {error.lexema}")
                for error in errores_lexicos
            ] + [
                ("Sintáctico", linea, columna, descripcion)
                for linea, columna, descripcion in errores_sintacticos
            ],
            Qt.AlignmentFlag.AlignCenter,
        )
        self.page_errores.table.setWordWrap(False)
        self.page_errores.table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.Stretch
        )

        self.set_pages([
            ("Tabla de análisis sintáctico", self.page_tabla),
            ("Corrida", self.page_corrida),
            ("Errores léxicos y sintácticos", self.page_errores),
        ], header=self.banner)
        self.set_traza(analizador, aceptada)

    @staticmethod
    def _crear_pagina_tabla_analisis(tabla):
        terminales = tabla.columnas_terminales if tabla else []
        no_terminales = tabla.columnas_no_terminales if tabla else []
        page = TablePage(
            ["Estado"] + terminales + no_terminales,
            "La tabla de análisis está vacía.",
        )
        table = page.table
        table.setWordWrap(False)
        table.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )
        table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        table.horizontalHeader().setStretchLastSection(False)
        table.horizontalHeader().resizeSection(0, escala.px(68))
        for column, simbolo in enumerate(terminales, start=1):
            table.horizontalHeader().resizeSection(
                column, escala.px(max(72, min(120, len(simbolo) * 9 + 20)))
            )
        offset = 1 + len(terminales)
        for column, simbolo in enumerate(no_terminales, start=offset):
            table.horizontalHeader().resizeSection(
                column, escala.px(max(90, min(170, len(simbolo) * 8 + 24)))
            )
        if tabla is not None:
            page.fill(
                (
                    [estado]
                    + [
                        _texto_accion(tabla, estado, terminal)
                        for terminal in terminales
                    ]
                    + [
                        _texto_ir_a(tabla, estado, no_terminal)
                        for no_terminal in no_terminales
                    ]
                    for estado in range(len(tabla.coleccion.estados))
                ),
                Qt.AlignmentFlag.AlignCenter,
            )
        return page

    @staticmethod
    def _texto_resultado(aceptada: bool, mensaje: str, programa: str) -> str:
        if aceptada:
            de = f" {programa}" if programa else ""
            return f"✓  El programa{de} es sintácticamente correcto (cadena aceptada)."
        return f"✗  {programa}: {mensaje}" if programa else f"✗  {mensaje}"

    def set_traza(self, analizador, aceptada: bool):
        pasos = list(zip(analizador.hist_pila, analizador.hist_entrada, analizador.hist_salida)) \
            if analizador is not None else []
        self.page_corrida.fill(
            (i, _simbolos(pila), _simbolos(entrada), salida)
            for i, (pila, entrada, salida) in enumerate(pasos, start=1)
        )

        # el último paso es el que decide (aceptar o error): en negritas
        if pasos:
            self.page_corrida.bold_row(len(pasos) - 1)
            if not aceptada:
                self.page_corrida.table.scrollToBottom()
