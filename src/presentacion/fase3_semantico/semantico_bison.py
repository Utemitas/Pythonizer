"""Ventana de resultados del analizador semántico Java→Python con Bison."""

import os
from typing import Dict

from PyQt6.QtWidgets import QHeaderView

from infraestructura.fase3_semantico.bison import ResultadoSemanticoBison
from presentacion.comun.results_window import ResultsWindow, TablePage


class SemanticoBisonWindow(ResultsWindow):
    def __init__(
        self,
        parent=None,
        resultado: ResultadoSemanticoBison = None,
        programa: str = "",
        ruta_resultado: str = "",
        *,
        colors: Dict = None,
        mensaje_resultado: str = "",
    ):
        resultado = resultado or ResultadoSemanticoBison()
        super().__init__(
            parent,
            title=f"Pythonizer — Analizador Semántico con Bison — {programa}".rstrip(" —"),
            colors=colors,
            size=(980, 620),
            min_size=(620, 420),
        )

        self.page_tokens = TablePage(
            ["Línea", "Columna", "Lexema", "Token"], "No se generaron tokens."
        )
        self.page_simbolos = TablePage(
            ["Identificador", "Tipo de dato", "Valor"],
            "No se encontraron identificadores.",
        )
        self.page_traduccion = TablePage(
            ["Línea", "Código Python"], "No se generó una traducción."
        )
        self.page_errores = TablePage(
            ["Tipo", "Línea", "Columna", "Descripción"],
            "No se encontraron errores.",
        )
        self.page_tokens.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        self.page_traduccion.table.setWordWrap(False)
        self.page_traduccion.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )

        if mensaje_resultado:
            mensaje = mensaje_resultado
        elif ruta_resultado:
            mensaje = (
                "EL RESULTADO FUE GUARDADO EN LA CARPETA:\n"
                f"{os.path.dirname(ruta_resultado)}\n"
                f"Archivo: {os.path.basename(ruta_resultado)}"
            )
        elif resultado.aceptado:
            mensaje = "No se pudo guardar el archivo de traducción."
        else:
            mensaje = "La traducción no se guardó porque el programa contiene errores."
        self.set_pages(
            [
                ("Tira de tokens", self.page_tokens),
                ("Tabla de símbolos", self.page_simbolos),
                ("Traducción", self.page_traduccion),
                ("Errores", self.page_errores),
            ],
            header=self.make_banner(mensaje, resultado.aceptado),
        )

        self.page_tokens.fill(resultado.tokens)
        self.page_simbolos.fill(resultado.simbolos)
        self.page_traduccion.fill(
            (linea, codigo)
            for linea, codigo in enumerate(resultado.traduccion.splitlines(), start=1)
        )
        self.page_errores.fill(resultado.errores)
        for indice, error in enumerate(resultado.errores):
            if error[0] == "Sintáctico":
                self.page_errores.bold_row(indice)
