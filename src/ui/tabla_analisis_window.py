"""
Ventana de resultados de la tabla de análisis sintáctico SLR(1) (gramáticas .txt).

Pestañas:
    Acciones   : Estado | terminales (y '$')  -> dj / rk / aceptar / error
    Ir_a       : Estado | no terminales       -> j
    Conflictos : solo si la gramática NO es SLR(1); una fila por cada
                 celda en conflicto (Estado | Símbolo | Acciones en pugna)

En la pestaña Acciones, las celdas en conflicto listan todas sus acciones
separadas por coma, p. ej. "d3, r1".

Uso:
    TablaAnalisisWindow(None, tabla).show()
"""

from PyQt6.QtCore import Qt

from ui.results_window import ResultsWindow, TablePage
from anaSIN.Tabla_Analisis.tabla_analisis import ERROR

_CENTRO = Qt.AlignmentFlag.AlignCenter


def _texto_accion(tabla, estado, terminal) -> str:
    """Celda de ACTION: los conflictos se muestran todos, separados por coma."""
    celda = (estado, terminal)
    if celda in tabla.conflictos:
        return ", ".join(tabla.conflictos[celda])
    return tabla.acciones.get(celda, "")


def _texto_ir_a(tabla, estado, no_terminal) -> str:
    valor = tabla.ir_a.get((estado, no_terminal), ERROR)
    return "" if valor == ERROR else str(valor)


class TablaAnalisisWindow(ResultsWindow):
    def __init__(self, parent=None, tabla=None, *, colors: dict = None):
        super().__init__(
            parent, title="Pythonizer — Tabla de análisis", colors=colors, size=(760, 520))

        terminales = tabla.columnas_terminales if tabla else []
        no_terminales = tabla.columnas_no_terminales if tabla else []
        vacio = "La tabla de análisis está vacía."

        self.page_acciones = TablePage(["Estado"] + terminales, vacio)
        self.page_ir_a = TablePage(["Estado"] + no_terminales, vacio)
        paginas = [("Acciones", self.page_acciones), ("Ir_a", self.page_ir_a)]

        # "Conflictos" solo existe cuando la gramática no es SLR(1).
        if tabla and tabla.conflictos:
            self.page_conflictos = TablePage(
                ["Estado", "Símbolo", "Acciones en conflicto"], "No hay conflictos.")
            paginas.append(("Conflictos", self.page_conflictos))

        self.set_pages(paginas)
        self.set_tabla(tabla)

    def set_tabla(self, tabla):
        if tabla is None:
            return
        estados = range(len(tabla.coleccion.estados))
        self.page_acciones.fill(
            ([e] + [_texto_accion(tabla, e, t) for t in tabla.columnas_terminales]
             for e in estados),
            _CENTRO,
        )
        self.page_ir_a.fill(
            ([e] + [_texto_ir_a(tabla, e, nt) for nt in tabla.columnas_no_terminales]
             for e in estados),
            _CENTRO,
        )
        if tabla.conflictos:
            self.page_conflictos.fill(
                ((estado, terminal, ", ".join(acciones))
                 for (estado, terminal), acciones in sorted(tabla.conflictos.items())),
                _CENTRO,
            )
