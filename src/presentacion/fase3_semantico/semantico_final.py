"""Ventana final del analizador semántico para programas Java."""

from presentacion.fase3_semantico.semantico import AnalizadorSemanticoWindow


class AnalizadorSemanticoFinalWindow(AnalizadorSemanticoWindow):
    """Especialización que reutiliza todas las páginas de resultados semánticos."""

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
        mensaje_resultado: str = "",
        traduccion: str = None,
    ):
        nombres = nombres or {}
        programa = nombres.get("programa", "")
        super().__init__(
            parent,
            analizador=analizador,
            tabla=tabla,
            tokens=tokens,
            textos=textos,
            nombres=nombres,
            aceptada=aceptada,
            errores_lexicos=errores_lexicos,
            errores_sintacticos=errores_sintacticos,
            colors=colors,
            title=f"Pythonizer — Analizador Semántico Final — {programa}".rstrip(" —"),
            solo_final=True,
            mensaje_resultado=mensaje_resultado,
            traduccion=traduccion,
        )
