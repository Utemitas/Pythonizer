"""Ventana integrada del analizador sintáctico final para programas Java."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QStyledItemDelegate

from dominio.fase1_lexico.modelo.error_lexico import ErrorLexico
from dominio.fase1_lexico.modelo.token import Token
from presentacion.comun import escala
from presentacion.comun.results_window import ResultsWindow, TablePage
from presentacion.fase2_sintactico.tabla_analisis import _texto_accion, _texto_ir_a


_CENTRO = Qt.AlignmentFlag.AlignCenter


def _simbolos(valores) -> str:
    return " ".join(str(valor) for valor in valores)


def _configurar_tabla(tabla, anchos=None, *, extender_ultima=False):
    tabla.setWordWrap(False)
    tabla.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    tabla.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    tabla.horizontalHeader().setStretchLastSection(extender_ultima)
    if anchos:
        for columna, ancho in enumerate(anchos):
            tabla.horizontalHeader().resizeSection(columna, escala.px(ancho))


class _TopeVisible(QStyledItemDelegate):
    """Si la pila no cabe se recorta el fondo: lo que importa es el tope."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.textElideMode = Qt.TextElideMode.ElideLeft


def _mostrar_tope(tabla, columna=1):
    tabla.setItemDelegateForColumn(columna, _TopeVisible(tabla))


class AnalizadorSintacticoFinalWindow(ResultsWindow):
    def __init__(
        self,
        parent=None,
        *,
        tokens: list[Token] = None,
        tabla=None,
        analizador=None,
        aceptada: bool = False,
        errores_lexicos: list[ErrorLexico] = None,
        errores_sintacticos: list[tuple] = None,
        programa: str = "",
        colors: dict = None,
    ):
        nombre = f" — {programa}" if programa else ""
        super().__init__(
            parent,
            title=f"Pythonizer — Analizador Sintáctico Final{nombre}",
            colors=colors,
            size=(1250, 760),
            min_size=(800, 520),
        )

        tokens = tokens or []
        errores_lexicos = errores_lexicos or []
        errores_sintacticos = errores_sintacticos or []
        total_errores = len(errores_lexicos) + len(errores_sintacticos)
        if aceptada:
            texto = f"✓  {programa}: análisis sintáctico correcto."
        else:
            texto = (
                f"✗  {programa}: se encontraron {total_errores} error(es) "
                "en el análisis."
            )
        banner = self.make_banner(texto, aceptada)

        self.page_tokens = TablePage(
            ["Línea", "Columna", "Lexema", "Token"],
            "No se generaron tokens.",
        )
        self.page_tokens.fill(
            (token.linea, token.columna, token.lexema, token.tipo_lexema)
            for token in tokens
        )
        _configurar_tabla(
            self.page_tokens.table,
            [90, 90, 400, 180],
            extender_ultima=True,
        )

        self.page_corrida = TablePage(
            ["Paso", "Pila", "Entrada", "Acción"],
            "El analizador no registró pasos.",
        )
        pasos = (
            zip(analizador.hist_pila, analizador.hist_entrada, analizador.hist_salida)
            if analizador is not None
            else []
        )
        pasos = list(pasos)
        self.page_corrida.fill(
            (i, _simbolos(pila), _simbolos(entrada), salida)
            for i, (pila, entrada, salida) in enumerate(pasos, start=1)
        )
        _configurar_tabla(
            self.page_corrida.table,
            [80, 650, 650, 500],
            extender_ultima=True,
        )
        _mostrar_tope(self.page_corrida.table)
        if pasos:
            self.page_corrida.bold_row(len(pasos) - 1)
            if not aceptada:
                self.page_corrida.table.scrollToBottom()

        self.page_tabla = (
            self._crear_pagina_tabla_analisis(tabla)
            if tabla
            else TablePage(["Estado"], "La tabla de análisis está vacía.")
        )
        self.page_errores = self._crear_pagina_errores(
            errores_lexicos, errores_sintacticos
        )
        paginas = [
            ("Tokens", self.page_tokens),
            ("Tabla de análisis", self.page_tabla),
            ("Corrida", self.page_corrida),
            ("Errores", self.page_errores),
        ]
        self.set_pages(paginas, header=banner)

    @staticmethod
    def _crear_pagina_tabla_analisis(tabla):
        terminales = tabla.columnas_terminales
        no_terminales = tabla.columnas_no_terminales
        page = TablePage(
            ["Estado"] + terminales + no_terminales,
            "La tabla de análisis está vacía.",
        )
        anchos = [68]
        anchos += [
            max(72, min(120, len(simbolo) * 9 + 20))
            for simbolo in terminales
        ]
        anchos += [
            max(90, min(170, len(simbolo) * 8 + 24))
            for simbolo in no_terminales
        ]
        _configurar_tabla(page.table, anchos)

        estados = range(len(tabla.coleccion.estados))
        page.fill(
            (
                [estado]
                + [_texto_accion(tabla, estado, terminal) for terminal in terminales]
                + [
                    _texto_ir_a(tabla, estado, no_terminal)
                    for no_terminal in no_terminales
                ]
            )
            for estado in estados
        )
        for fila in range(page.table.rowCount()):
            for columna in range(page.table.columnCount()):
                item = page.table.item(fila, columna)
                if item:
                    item.setTextAlignment(_CENTRO)
        return page

    @staticmethod
    def _crear_pagina_errores(errores_lexicos, errores_sintacticos):
        page = TablePage(
            ["Tipo", "Línea", "Columna", "Descripción"],
            "No se encontraron errores.",
        )
        filas = [
            ("Léxico", error.linea, error.columna, f"{error.mensaje}: {error.lexema}")
            for error in errores_lexicos
        ]
        filas += [
            ("Sintáctico", linea, columna, descripcion)
            for linea, columna, descripcion in errores_sintacticos
        ]
        page.fill(filas, _CENTRO)
        _configurar_tabla(page.table, [105, 80, 80, 600], extender_ultima=True)
        page.table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
        )
        for fila in range(page.table.rowCount()):
            item = page.table.item(fila, 3)
            if item is not None:
                item.setToolTip(item.text())
        return page
