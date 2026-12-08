"""
Ventana del analizador sintáctico-semántico LR (gramáticas de clase).

Pestañas generales:
    Gramática | Acciones | Programa | Tokens | Tabla LR | Corrida | Resultado |
    Tabla de Símbolos | Errores

- Gramática, Acciones y Programa: el texto de cada archivo con número de línea.
- Corrida: Paso | Pila | Entrada | Salida | Acciones semánticas, donde la última
  columna dice qué acción se ejecutó en cada reducción y su valor (o si quedó
  pendiente por un atributo heredado que aún no se conoce).
- Resultado: la traducción final y el árbol de análisis anotado.

Uso:
    AnalizadorSemanticoWindow(None, analizador=AnaSemLR(...), ...).show()
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHeaderView, QLabel, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from dominio.fase3_semantico.esquema_traduccion import formatear_valor
from presentacion.fase2_sintactico.sintactico_final import (
    AnalizadorSintacticoFinalWindow, _configurar_tabla, _mostrar_tope,
)
from presentacion.comun import escala
from presentacion.comun.editor_widget import CodeEditor
from presentacion.comun.results_window import ResultsWindow, TablePage
from presentacion.comun.settings import border_for, rgba, tint

_CENTRO = Qt.AlignmentFlag.AlignCenter


def _simbolos(valores) -> str:
    return " ".join(str(valor) for valor in valores)


class AnalizadorSemanticoWindow(ResultsWindow):
    def __init__(
        self,
        parent=None,
        *,
        analizador=None,
        tabla=None,
        tokens=None,
        textos: dict = None,
        nombres: dict = None,
        aceptada: bool = False,
        errores_lexicos=None,
        errores_sintacticos=None,
        colors: dict = None,
        title: str = None,
        solo_final: bool = False,
        mensaje_resultado: str = "",
        traduccion: str = None,
    ):
        """`textos` y `nombres` tienen las llaves 'gramatica', 'acciones' y
        'programa' (contenido y nombre de archivo de cada uno)."""
        textos = textos or {}
        nombres = nombres or {}
        programa = nombres.get("programa", "")
        super().__init__(
            parent,
            title=title or f"Pythonizer — Analizador Semántico LR — {programa}".rstrip(" —"),
            colors=colors,
            size=(1250, 780),
            min_size=(820, 540),
        )

        tokens = tokens or []
        errores_lexicos = errores_lexicos or []
        errores_sintacticos = errores_sintacticos or []
        errores_semanticos = list(getattr(analizador, "errores_semanticos", []) or [])
        total = len(errores_lexicos) + len(errores_sintacticos) + len(errores_semanticos)
        correcto = aceptada and total == 0

        texto_banner = self._texto_resultado(correcto, total, nombres)
        if mensaje_resultado:
            texto_banner = f"{texto_banner}\n{mensaje_resultado}"
        banner = self.make_banner(texto_banner, correcto)
        self._traduccion_final = traduccion    # sustituye a la del analizador

        if solo_final:
            paginas = [
                ("Código original", self._pagina_texto(textos.get("programa", ""))),
                ("Tokens", self._pagina_tokens(tokens)),
                ("Tabla LR", self._pagina_tabla(tabla)),
                ("Corrida", self._pagina_corrida(analizador, aceptada)),
                ("Traducción", self._pagina_traduccion(analizador)),
                ("Árbol de análisis", self._pagina_arbol(analizador)),
                ("Tabla de Símbolos", self._pagina_tabla_simbolos(analizador)),
                ("Errores", self._pagina_errores(
                    errores_lexicos, errores_sintacticos, errores_semanticos)),
            ]
        else:
            paginas = [
                ("Gramática", self._pagina_texto(textos.get("gramatica", ""))),
                ("Acciones", self._pagina_texto(textos.get("acciones", ""))),
                ("Programa", self._pagina_texto(textos.get("programa", ""))),
                ("Tokens", self._pagina_tokens(tokens)),
                ("Tabla LR", self._pagina_tabla(tabla)),
                ("Corrida", self._pagina_corrida(analizador, aceptada)),
                ("Resultado", self._pagina_resultado(analizador)),
                ("Tabla de Símbolos", self._pagina_tabla_simbolos(analizador)),
                ("Errores", self._pagina_errores(
                    errores_lexicos, errores_sintacticos, errores_semanticos)),
            ]
        self.set_pages(paginas, header=banner)
        escala.estilo(self, escala.estilo_base(self) + self._qss_extra())

    # ------------------------------------------------------------------
    @staticmethod
    def _texto_resultado(correcto, total, nombres):
        archivos = " + ".join(
            nombres[llave] for llave in ("gramatica", "acciones", "programa") if nombres.get(llave)
        )
        if correcto:
            return f"✓  {archivos}: análisis sintáctico-semántico correcto."
        return f"✗  {archivos}: se encontraron {total} error(es) (ver pestaña Errores)."

    def _pagina_texto(self, texto):
        vista = CodeEditor()
        vista.highlighter.setDocument(None)
        vista.apply_colors(
            self.colors["workspace_bg"], self.colors["text_color"], self.colors["selection_bg"])
        vista.setPlainText(texto)
        vista.setReadOnly(True)
        vista.setLineWrapMode(CodeEditor.LineWrapMode.NoWrap)
        return vista

    @staticmethod
    def _pagina_tokens(tokens):
        page = TablePage(["Línea", "Columna", "Lexema", "Token"], "No se generaron tokens.")
        page.fill(
            (token.linea, token.columna, token.lexema, token.tipo_lexema)
            for token in tokens
        )
        _configurar_tabla(page.table, [90, 90, 400, 180], extender_ultima=True)
        return page

    @staticmethod
    def _pagina_tabla(tabla):
        if tabla is None:
            return TablePage(["Estado"], "La tabla de análisis está vacía.")
        return AnalizadorSintacticoFinalWindow._crear_pagina_tabla_analisis(tabla)

    @staticmethod
    def _pagina_corrida(analizador, aceptada):
        page = TablePage(
            ["Paso", "Pila", "Entrada", "Salida", "Acciones semánticas"],
            "El analizador no registró pasos.",
        )
        if analizador is None:
            return page
        semantica = getattr(analizador, "hist_semantica", None) or [[]] * len(analizador.hist_salida)
        pasos = list(zip(
            analizador.hist_pila, analizador.hist_entrada, analizador.hist_salida, semantica))
        page.fill(
            (i, _simbolos(pila), _simbolos(entrada), salida, "\n".join(lineas))
            for i, (pila, entrada, salida, lineas) in enumerate(pasos, start=1)
        )
        tabla = page.table
        _configurar_tabla(tabla, [60, 330, 260, 230], extender_ultima=True)
        _mostrar_tope(tabla)
        # las acciones se ven completas (con scroll horizontal si no caben)
        tabla.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        tabla.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        for fila in range(tabla.rowCount()):
            tabla.item(fila, 0).setTextAlignment(_CENTRO)
            item = tabla.item(fila, 4)
            if item.text():
                item.setToolTip(item.text())
        if pasos:
            page.bold_row(len(pasos) - 1)
            if not aceptada:
                tabla.scrollToBottom()
        return page

    def _pagina_resultado(self, analizador):
        pagina = QWidget()
        layout = QVBoxLayout(pagina)
        layout.setContentsMargins(0, 0, 0, 0)
        escala.seguir(pagina, lambda l=layout: l.setSpacing(escala.px(8)))

        layout.addWidget(self._titulo("Traducción"))
        vista = self._pagina_traduccion(analizador)
        escala.seguir(vista, lambda: vista.setMaximumHeight(escala.px(170)))
        layout.addWidget(vista)

        layout.addWidget(self._titulo("Árbol de análisis anotado"))
        layout.addWidget(self._vista_arbol(analizador), 1)
        return pagina

    @staticmethod
    def _texto_traduccion(analizador):
        traduccion = getattr(analizador, "traduccion", None)
        return (
            traduccion if isinstance(traduccion, str)
            else (formatear_valor(traduccion) if traduccion is not None
                  else "(sin traducción: el análisis no terminó o la gramática no calcula trad)")
        )

    def _pagina_traduccion(self, analizador):
        return self._pagina_texto(
            self._traduccion_final or self._texto_traduccion(analizador))

    def _pagina_arbol(self, analizador):
        pagina = QWidget()
        layout = QVBoxLayout(pagina)
        layout.setContentsMargins(0, 0, 0, 0)
        escala.seguir(pagina, lambda l=layout: l.setSpacing(escala.px(8)))
        layout.addWidget(self._titulo("Árbol de análisis anotado"))
        layout.addWidget(self._vista_arbol(analizador), 1)
        return pagina

    def _vista_arbol(self, analizador):
        raiz = getattr(analizador, "raiz", None)
        arbol = QTreeWidget()
        arbol.setObjectName("arbolSemantico")
        arbol.setHeaderLabels(["Símbolo", "Atributos", "Tokens que cubre"])
        arbol.setAlternatingRowColors(True)
        arbol.setUniformRowHeights(True)
        if raiz is not None:
            arbol.addTopLevelItem(self._item_arbol(raiz))
            arbol.expandAll()
        # símbolo y atributos completos; los tokens ocupan el resto
        encabezado = arbol.header()
        encabezado.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        encabezado.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        encabezado.setStretchLastSection(True)
        return arbol

    def _item_arbol(self, nodo):
        if nodo.es_hoja:
            atributos = f"lexema = {nodo.valor('lexema')}"
        else:
            atributos = ",  ".join(
                f"{nombre} = {formatear_valor(atributo.valor) if atributo.calculado else '?'}"
                for nombre, atributo in nodo.atributos.items()
            )
        item = QTreeWidgetItem([nodo.simbolo, atributos, nodo.cobertura()])
        for hijo in nodo.hijos:
            item.addChild(self._item_arbol(hijo))
        return item

    def _titulo(self, texto):
        etiqueta = QLabel(texto)
        etiqueta.setObjectName("tituloSeccion")
        return etiqueta

    @staticmethod
    def _pagina_tabla_simbolos(analizador):
        page = TablePage(
            ["Nombre", "Tipo", "Valor", "Categoría", "Método/Función", "Línea", "Apariciones"],
            "No hay símbolos registrados.",
        )
        if analizador is not None:
            simbolos = getattr(analizador, "tabla_simbolos", []) or []
            page.fill(
                (
                    simbolo.nombre,
                    simbolo.tipo_dato,
                    "" if simbolo.valor is None else str(simbolo.valor),
                    simbolo.categoria,
                    simbolo.metodo_funcion,
                    simbolo.primera_linea,
                    simbolo.contador,
                )
                for simbolo in simbolos
            )
        _configurar_tabla(
            page.table,
            [150, 100, 220, 100, 180, 70, 100],
            extender_ultima=False,
        )
        return page

    @staticmethod
    def _pagina_errores(lexicos, sintacticos, semanticos):
        page = TablePage(
            ["Tipo", "Línea", "Columna", "Descripción"], "No se encontraron errores.")
        filas = [
            ("Léxico", error.linea, error.columna, f"{error.mensaje}: {error.lexema}")
            for error in lexicos
        ]
        filas += [("Sintáctico", linea, columna, descripcion)
                  for linea, columna, descripcion in sintacticos]
        filas += [("Semántico", "", "", descripcion) for descripcion in semanticos]
        page.fill(filas, _CENTRO)
        _configurar_tabla(page.table, [105, 80, 80, 600], extender_ultima=True)
        for fila in range(page.table.rowCount()):
            item = page.table.item(fila, 3)
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            item.setToolTip(item.text())
        return page

    def _qss_extra(self):
        c = self.colors
        texto = c["text_color"]
        fondo = c["table_bg"]
        linea = border_for(fondo)
        cabecera = c["sidebar_bg"] if c["sidebar_bg"] != fondo else tint(fondo, 3)
        return f"""
            QTreeWidget#arbolSemantico {{
                background-color: {fondo};
                alternate-background-color: {tint(fondo, 2)};
                color: {texto};
                border: 1px solid {linea};
                font-size: 13px;
                outline: 0;
            }}
            QTreeWidget#arbolSemantico::item:selected {{
                background-color: {c['selection_bg']};
                color: {texto};
            }}
            QTreeWidget#arbolSemantico QHeaderView::section {{
                background-color: {cabecera};
            }}
            QLabel#tituloSeccion {{
                color: {rgba(texto, 0.75)};
                font-size: 11px;
                font-weight: 600;
            }}
        """
