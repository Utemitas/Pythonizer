from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

from PyQt6.QtWidgets import QPlainTextEdit, QTextEdit, QToolTip, QWidget
from PyQt6.QtGui import (
    QPainter, QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QTextCursor, QPen
)
from PyQt6.QtCore import Qt, QEvent, QRect, QRectF, QSize, QRegularExpression

from presentacion.comun import escala
from presentacion.comun.results_window import ERROR_COLOR
from presentacion.comun.settings import is_dark, tint, scrollbar_qss


JAVA_KEYWORDS = [
    "abstract", "assert", "boolean", "break", "byte", "case", "catch",
    "char", "class", "const", "continue", "default", "do", "double",
    "else", "enum", "extends", "final", "finally", "float", "for",
    "goto", "if", "implements", "import", "instanceof", "int",
    "interface", "long", "native", "new", "package", "private",
    "protected", "public", "return", "short", "static", "strictfp",
    "super", "switch", "synchronized", "this", "throw", "throws",
    "transient", "try", "void", "volatile", "while", "var", "record",
    "true", "false", "null",
]


# Palabras de control de flujo: VS Code las pinta en morado, aparte del resto.
JAVA_CONTROL_KEYWORDS = {
    "break", "case", "catch", "continue", "default", "do", "else", "finally",
    "for", "if", "return", "switch", "throw", "try", "while",
}

# Paletas de resaltado: la oscura es la de VS Code Dark+, la clara la de Light+
# (los colores pastel del tema oscuro casi no se ven sobre fondo blanco).
DARK_SYNTAX = {
    "keyword": "#569cd6", "control": "#c586c0", "type": "#4ec9b0",
    "function": "#dcdcaa", "string": "#ce9178", "number": "#b5cea8",
    "annotation": "#dcdcaa", "comment": "#6a9955",
}
LIGHT_SYNTAX = {
    "keyword": "#0000ff", "control": "#af00db", "type": "#267f99",
    "function": "#795e26", "string": "#a31515", "number": "#098658",
    "annotation": "#795e26", "comment": "#008000",
}

# Fuente del editor: la de VS Code en cada sistema, con respaldos.
EDITOR_FONTS = ["Consolas", "Droid Sans Mono", "DejaVu Sans Mono", "Noto Sans Mono", "monospace"]
EDITOR_FONT_PX = 14

INDENT = "    "
INDENT_COLS = len(INDENT)
_PARES = {"(": ")", "[": "]", "{": "}"}
_CIERRES = set(_PARES.values())
_COMILLAS = {'"', "'"}
_EN_COMENTARIO = "comentario"
# solo se autocompleta si después no hay código pegado al cursor
_PERMITEN_AUTOCIERRE = set(" \t)]};,")


@dataclass
class Diagnostico:
    """Error que se subraya en el editor. Línea y columna empiezan en 1."""
    linea: int
    columna: int
    mensaje: str
    longitud: int = 1


def _unidades_utf16(texto: str) -> int:
    """Qt mide las posiciones en UTF-16: un emoji ocupa 2, en Python 1."""
    return len(texto.encode("utf-16-le", "surrogatepass")) // 2


class JavaHighlighter(QSyntaxHighlighter):
    def __init__(self, document, dark: bool = True):
        super().__init__(document)
        self._dark = dark
        self._build_rules()

    def set_dark(self, dark: bool):
        """Cambia entre la paleta oscura y la clara y vuelve a resaltar."""
        if dark == self._dark:
            return
        self._dark = dark
        self._build_rules()
        if self.document() is not None:
            self.rehighlight()

    def _build_rules(self):
        pal = DARK_SYNTAX if self._dark else LIGHT_SYNTAX
        self.rules = []

        # Llamadas a funciones: nombre seguido de "(" (las palabras reservadas
        # como if/for/while se sobrescriben con su color en la regla siguiente)
        function_format = QTextCharFormat()
        function_format.setForeground(QColor(pal["function"]))
        self.rules.append((QRegularExpression(r"\b[a-z_][A-Za-z0-9_]*(?=\s*\()"), function_format))

        kw_format = QTextCharFormat()
        kw_format.setForeground(QColor(pal["keyword"]))
        control_format = QTextCharFormat()
        control_format.setForeground(QColor(pal["control"]))
        for kw in JAVA_KEYWORDS:
            pattern = QRegularExpression(r"\b" + kw + r"\b")
            fmt = control_format if kw in JAVA_CONTROL_KEYWORDS else kw_format
            self.rules.append((pattern, fmt))

        # Tipos comunes (mayúscula inicial) - heurística simple
        type_format = QTextCharFormat()
        type_format.setForeground(QColor(pal["type"]))
        self.rules.append((QRegularExpression(r"\b[A-Z][A-Za-z0-9_]*\b"), type_format))

        # Strings
        string_format = QTextCharFormat()
        string_format.setForeground(QColor(pal["string"]))
        self.rules.append((QRegularExpression(r'"[^"\\]*(\\.[^"\\]*)*"'), string_format))
        self.rules.append((QRegularExpression(r"'[^'\\]*(\\.[^'\\]*)*'"), string_format))

        # Números
        number_format = QTextCharFormat()
        number_format.setForeground(QColor(pal["number"]))
        self.rules.append((QRegularExpression(r"\b[0-9]+\.?[0-9]*[fFdDlL]?\b"), number_format))

        # Anotaciones @Override, etc.
        annotation_format = QTextCharFormat()
        annotation_format.setForeground(QColor(pal["annotation"]))
        self.rules.append((QRegularExpression(r"@\w+"), annotation_format))

        # Comentario de línea
        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor(pal["comment"]))
        self.single_comment_pattern = QRegularExpression(r"//[^\n]*")

        # Comentario de bloque
        self.comment_start = QRegularExpression(r"/\*")
        self.comment_end = QRegularExpression(r"\*/")

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                m = it.next()
                self.setFormat(m.capturedStart(), m.capturedLength(), fmt)

        # línea // ... (se aplica después para tener prioridad)
        it = self.single_comment_pattern.globalMatch(text)
        while it.hasNext():
            m = it.next()
            self.setFormat(m.capturedStart(), m.capturedLength(), self.comment_format)

        # bloque /* ... */ multi-línea
        self.setCurrentBlockState(0)
        start_index = 0
        if self.previousBlockState() != 1:
            start_index = self.comment_start.match(text).capturedStart()

        while start_index >= 0:
            end_match = self.comment_end.match(text, start_index)
            end_index = end_match.capturedStart()
            if end_index == -1:
                self.setCurrentBlockState(1)
                comment_length = len(text) - start_index
            else:
                comment_length = end_index - start_index + end_match.capturedLength()
            self.setFormat(start_index, comment_length, self.comment_format)
            next_match = self.comment_start.match(text, start_index + comment_length)
            start_index = next_match.capturedStart()


PYTHON_KEYWORDS = {
    "False", "None", "True", "and", "as", "assert", "class", "def", "del",
    "from", "global", "import", "in", "is", "lambda", "nonlocal", "not", "or", "self",
}
PYTHON_CONTROL_KEYWORDS = {
    "break", "continue", "elif", "else", "except", "finally", "for", "if", "pass",
    "raise", "return", "try", "while", "with", "yield", "match", "case",
}


class PythonHighlighter(JavaHighlighter):
    """Resaltado del Python generado, con la misma paleta que el de Java."""

    # en un solo recorrido: un "#" dentro de una cadena no es un comentario
    _PIEZAS = QRegularExpression(
        r"""("(?:[^"\\]|\\.)*"?|'(?:[^'\\]|\\.)*'?)|(#.*)|(@\w+)"""
        r"""|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_]\w*\b)(\s*\()?""")

    def _build_rules(self):
        pal = DARK_SYNTAX if self._dark else LIGHT_SYNTAX
        self.formatos = {}
        for nombre, color in pal.items():
            formato = QTextCharFormat()
            formato.setForeground(QColor(color))
            self.formatos[nombre] = formato

    def highlightBlock(self, text):
        it = self._PIEZAS.globalMatch(text)
        while it.hasNext():
            m = it.next()
            for grupo, clase in ((1, "string"), (2, "comment"), (3, "annotation"),
                                 (4, "number"), (5, None)):
                palabra = m.captured(grupo)
                if not palabra:
                    continue
                if clase is None:
                    if palabra in PYTHON_CONTROL_KEYWORDS:
                        clase = "control"
                    elif palabra in PYTHON_KEYWORDS:
                        clase = "keyword"
                    elif palabra[0].isupper():
                        clase = "type"
                    elif m.captured(6):
                        clase = "function"
                if clase:
                    self.setFormat(m.capturedStart(grupo), m.capturedLength(grupo),
                                   self.formatos[clase])


class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class CodeEditor(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.line_number_area = LineNumberArea(self)

        self._bg_color = "#ffffff"
        self._fg_color = "#2b2b2b"
        self._sel_color = "#cfe3f8"
        self.es_python = False

        font = QFont()
        font.setFamilies(EDITOR_FONTS)
        font.setPixelSize(EDITOR_FONT_PX)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)

        self.update_line_number_area_width(0)
        self.highlight_current_line()

        self.highlighter = JavaHighlighter(self.document(), dark=is_dark(self._bg_color))
        self.apply_colors(self._bg_color, self._fg_color, self._sel_color)

        self._marcas: List[Tuple[QTextCursor, str]] = []  # (texto marcado, mensaje)
        self.document().contentsChange.connect(self._quitar_marcas_editadas)
        escala.seguir(self, self.aplicar_escala)

    def usar_python(self) -> None:
        """El editor pasa a resaltar y sangrar Python."""
        self.es_python = True
        self.highlighter.setDocument(None)
        self.highlighter = PythonHighlighter(self.document(), dark=is_dark(self._bg_color))

    # ---------------------------------------------------------------- zoom
    def aplicar_escala(self) -> None:
        """Ajusta letra, cursor, tabuladores y margen de números de línea (el
        zoomIn de Qt no sirve con tamaños en píxeles)."""
        font = self.font()
        font.setPixelSize(escala.px(EDITOR_FONT_PX))
        self.setFont(font)
        self.line_number_area.setFont(font)
        self.setCursorWidth(escala.px(2))
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.update_line_number_area_width(0)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))
        self.viewport().update()
        self.line_number_area.update()

    # ------------------------------------------------------- errores en rojo
    def set_diagnostics(self, diagnosticos: Iterable[Diagnostico]) -> None:
        """Reemplaza los errores marcados; con una lista vacía los quita."""
        mensajes = {}
        for d in diagnosticos:
            rango = self._rango_de(d)
            if rango is not None:
                mensajes.setdefault(rango, []).append(d.mensaje)

        self._marcas = []
        for (inicio, fin), textos in sorted(mensajes.items()):
            cursor = QTextCursor(self.document())
            cursor.setPosition(inicio)
            cursor.setPosition(fin, QTextCursor.MoveMode.KeepAnchor)
            self._marcas.append((cursor, "\n".join(dict.fromkeys(textos))))
        self._aplicar_marcas()

    def _rango_de(self, d: Diagnostico) -> Optional[Tuple[int, int]]:
        block = self.document().findBlockByNumber(d.linea - 1)
        if not block.isValid():
            block = self.document().lastBlock()
        texto = block.text()
        inicio = d.columna - 1
        longitud = max(1, d.longitud)

        # p. ej. "fin de archivo": se marca lo último que se escribió
        if inicio >= len(texto.rstrip()):
            while block.isValid() and not block.text().strip():
                block = block.previous()
            if not block.isValid():
                return None
            texto = block.text()
            inicio, longitud = len(texto.rstrip()) - 1, 1

        fin = min(inicio + longitud, len(texto))
        return (
            block.position() + _unidades_utf16(texto[:inicio]),
            block.position() + _unidades_utf16(texto[:fin]),
        )

    def _aplicar_marcas(self) -> None:
        subrayado = QTextCharFormat()
        subrayado.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
        subrayado.setUnderlineColor(QColor(ERROR_COLOR))

        selecciones = []
        for cursor, _ in self._marcas:
            seleccion = QTextEdit.ExtraSelection()
            seleccion.cursor = cursor
            seleccion.format = subrayado
            selecciones.append(seleccion)
        self.setExtraSelections(selecciones)
        self.viewport().update()  # el fondo de las líneas se pinta en paintEvent
        self.line_number_area.update()

    def _pintar_lineas_con_error(self, event) -> None:
        """Fondo rojo de lado a lado; una sola vez por línea para que dos errores
        en el mismo renglón no lo oscurezcan."""
        if not self._marcas:
            return
        bloques = {c.block().blockNumber(): c.block() for c, _ in self._marcas}
        painter = QPainter(self.viewport())
        for block in bloques.values():
            geo = self.blockBoundingGeometry(block).translated(self.contentOffset())
            if geo.bottom() >= event.rect().top() and geo.top() <= event.rect().bottom():
                painter.fillRect(
                    QRectF(0, geo.top(), self.viewport().width(), geo.height()),
                    QColor(229, 20, 0, 45),
                )
        painter.end()

    def _quitar_marcas_editadas(self, posicion: int, _quitados: int, agregados: int) -> None:
        """Al editar una línea marcada desaparecen sus marcas; las demás siguen
        en su lugar porque sus cursores se mueven junto con el texto."""
        if not self._marcas:
            return
        documento = self.document()
        primera = documento.findBlock(posicion).blockNumber()
        # un Enter al final de la línea anterior no toca la siguiente
        ultima = documento.findBlock(posicion + max(agregados - 1, 0)).blockNumber()
        vivas = [
            (cursor, mensaje) for cursor, mensaje in self._marcas
            if not primera <= cursor.block().blockNumber() <= ultima
        ]
        if len(vivas) != len(self._marcas):
            self._marcas = vivas
            self._aplicar_marcas()

    def viewportEvent(self, event):
        if event.type() == QEvent.Type.ToolTip:
            numero = self.cursorForPosition(event.pos()).block().blockNumber()
            mensajes = [m for c, m in self._marcas if c.block().blockNumber() == numero]
            if mensajes:
                QToolTip.showText(event.globalPos(), "\n".join(mensajes), self.viewport())
            else:
                QToolTip.hideText()
            return True
        return super().viewportEvent(event)

    # ------------------------------------------------- escritura automática
    def keyPressEvent(self, event):
        if not self.isReadOnly() and self._atender_tecla(event):
            event.accept()
            return
        super().keyPressEvent(event)

    def _atender_tecla(self, event) -> bool:
        tecla = event.key()
        texto = event.text()
        sin_modificadores = (
            event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        ) == Qt.KeyboardModifier.NoModifier

        if tecla in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and sin_modificadores:
            self._nueva_linea()
            return True
        if tecla == Qt.Key.Key_Backspace and sin_modificadores:
            return self._borrar_par_vacio() or self._borrar_sangria()
        if texto in _PARES:
            self._abrir(texto)
            return True
        if texto in _CIERRES:
            return self._cerrar(texto)
        if texto in _COMILLAS:
            return self._comilla(texto)
        return False

    @staticmethod
    def _partes_linea(cursor: QTextCursor) -> Tuple[str, str]:
        """Texto de la línea antes y después del cursor."""
        antes = QTextCursor(cursor)
        antes.movePosition(
            QTextCursor.MoveOperation.StartOfBlock, QTextCursor.MoveMode.KeepAnchor)
        despues = QTextCursor(cursor)
        despues.movePosition(
            QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        return antes.selectedText(), despues.selectedText()

    @staticmethod
    def _contexto(cursor: QTextCursor, antes: str) -> str:
        """Dónde está el cursor: la comilla de la cadena abierta, _EN_COMENTARIO
        o "" si está en código."""
        # el resaltador deja el estado 1 en las líneas que terminan dentro de /* */
        en_bloque = cursor.block().previous().userState() == 1
        comilla = ""
        i = 0
        while i < len(antes):
            caracter = antes[i]
            par = antes[i:i + 2]
            if en_bloque:
                if par == "*/":
                    en_bloque = False
                    i += 1
            elif comilla:
                if caracter == "\\":
                    i += 1
                elif caracter == comilla:
                    comilla = ""
            elif par == "//":
                return _EN_COMENTARIO
            elif par == "/*":
                en_bloque = True
                i += 1
            elif caracter in _COMILLAS:
                comilla = caracter
            i += 1
        return _EN_COMENTARIO if en_bloque else comilla

    @staticmethod
    def _espacios_hasta_tope(antes: str) -> int:
        """Espacios a quitar para regresar al nivel de sangría anterior."""
        columnas = 0
        for caracter in antes:
            columnas += INDENT_COLS - columnas % INDENT_COLS if caracter == "\t" else 1
        return min(columnas % INDENT_COLS or INDENT_COLS, len(antes) - len(antes.rstrip(" ")))

    def _nueva_linea(self) -> None:
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.removeSelectedText()
        antes, despues = self._partes_linea(cursor)
        sangria = antes[:len(antes) - len(antes.lstrip(" \t"))]
        ultimo = antes.rstrip()[-1:]

        if self.es_python and ultimo == ":":
            cursor.insertText("\n" + sangria + INDENT)
        elif ultimo in _PARES:
            interior = sangria + ("\t" if "\t" in sangria else INDENT)
            cursor.insertText("\n" + interior)
            if despues.lstrip()[:1] == _PARES[ultimo]:
                # {|} -> el cierre baja a su propia línea y el cursor queda en medio
                posicion = cursor.position()
                cursor.insertText("\n" + sangria)
                cursor.setPosition(posicion)
        else:
            cursor.insertText("\n" + sangria)
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    def _insertar_par(self, cursor: QTextCursor, apertura: str, cierre: str) -> None:
        """Pone el par con el cursor en medio. Con texto seleccionado, lo
        encierra en lugar de reemplazarlo."""
        cursor.beginEditBlock()
        if cursor.hasSelection():
            inicio, fin = cursor.selectionStart(), cursor.selectionEnd()
            cursor.insertText(apertura + cursor.selection().toPlainText() + cierre)
            cursor.setPosition(inicio + 1)
            cursor.setPosition(fin + 1, QTextCursor.MoveMode.KeepAnchor)
        else:
            cursor.insertText(apertura + cierre)
            cursor.movePosition(QTextCursor.MoveOperation.Left)
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    def _abrir(self, apertura: str) -> None:
        cursor = self.textCursor()
        siguiente = self._partes_linea(cursor)[1][:1]
        if cursor.hasSelection() or not siguiente or siguiente in _PERMITEN_AUTOCIERRE:
            self._insertar_par(cursor, apertura, _PARES[apertura])
        else:
            cursor.insertText(apertura)
            self.setTextCursor(cursor)

    def _comilla(self, comilla: str) -> bool:
        cursor = self.textCursor()
        if cursor.hasSelection():
            self._insertar_par(cursor, comilla, comilla)
            return True

        antes, despues = self._partes_linea(cursor)
        # una comilla escapada (\") nunca cierra ni se autocompleta
        if (len(antes) - len(antes.rstrip("\\"))) % 2:
            return False

        contexto = self._contexto(cursor, antes)
        if contexto == comilla and despues[:1] == comilla:
            cursor.movePosition(QTextCursor.MoveOperation.Right)
            self.setTextCursor(cursor)
            return True

        anterior = antes[-1:]
        pegada_a_palabra = anterior.isalnum() or anterior == "_"  # p. ej. don't
        if (contexto or pegada_a_palabra
                or (despues and despues[0] not in _PERMITEN_AUTOCIERRE)):
            return False
        self._insertar_par(cursor, comilla, comilla)
        return True

    def _cerrar(self, cierre: str) -> bool:
        cursor = self.textCursor()
        if cursor.hasSelection():
            return False
        antes, despues = self._partes_linea(cursor)

        # escribir el cierre que ya estaba puesto solo pasa por encima de él
        if despues[:1] == cierre:
            cursor.movePosition(QTextCursor.MoveOperation.Right)
            self.setTextCursor(cursor)
            return True

        # una "}" al inicio de la línea regresa un nivel de sangría
        if cierre == "}" and antes and not antes.strip():
            quitar = 1 if antes.endswith("\t") else self._espacios_hasta_tope(antes)
            cursor.beginEditBlock()
            cursor.movePosition(
                QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor, quitar)
            cursor.insertText(cierre)
            cursor.endEditBlock()
            self.setTextCursor(cursor)
            return True
        return False

    def _borrar_par_vacio(self) -> bool:
        cursor = self.textCursor()
        if cursor.hasSelection():
            return False
        antes, despues = self._partes_linea(cursor)
        anterior = antes[-1:]
        if anterior in _COMILLAS:
            # entre "a"|"b" las dos comillas son de cadenas distintas
            vacio = despues[:1] == anterior and self._contexto(cursor, antes) == anterior
        else:
            vacio = anterior in _PARES and despues[:1] == _PARES[anterior]
        if not vacio:
            return False
        cursor.beginEditBlock()
        cursor.deletePreviousChar()
        cursor.deleteChar()
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        return True

    def _borrar_sangria(self) -> bool:
        """En la sangría, Backspace regresa un nivel completo (como VS Code)."""
        cursor = self.textCursor()
        if cursor.hasSelection():
            return False
        antes = self._partes_linea(cursor)[0]
        if not antes.endswith(" ") or antes.strip():
            return False
        cursor.beginEditBlock()
        cursor.movePosition(
            QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.KeepAnchor,
            self._espacios_hasta_tope(antes))
        cursor.removeSelectedText()
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        return True

    # ------------------------------------------------------- guías de sangría
    @staticmethod
    def _nivel_sangria(block) -> Optional[int]:
        """Niveles de sangría del renglón; None si está en blanco."""
        texto = block.text()
        if not texto.strip():
            return None
        columnas = 0
        for caracter in texto:
            if caracter == " ":
                columnas += 1
            elif caracter == "\t":
                columnas += INDENT_COLS - columnas % INDENT_COLS
            else:
                break
        return columnas // INDENT_COLS

    def _nivel_vecino(self, block, hacia_arriba: bool) -> int:
        block = block.previous() if hacia_arriba else block.next()
        while block.isValid():
            nivel = self._nivel_sangria(block)
            if nivel is not None:
                return nivel
            block = block.previous() if hacia_arriba else block.next()
        return 0

    def _guias_de(self, block) -> int:
        nivel = self._nivel_sangria(block)
        if nivel is not None:
            return nivel
        # los renglones en blanco continúan las guías de su alrededor
        arriba = self._nivel_vecino(block, True)
        abajo = self._nivel_vecino(block, False)
        return arriba if arriba == abajo else min(arriba, abajo) + 1

    def _pintar_guias(self, event) -> None:
        tope = event.rect().bottom()
        separacion = self.fontMetrics().horizontalAdvance(" ") * INDENT_COLS
        margen = self.document().documentMargin()
        painter = QPainter(self.viewport())
        painter.setPen(QPen(QColor(tint(self._bg_color, 14 if not is_dark(self._bg_color) else 40)), 1))

        block = self.firstVisibleBlock()
        while block.isValid():
            geo = self.blockBoundingGeometry(block).translated(self.contentOffset())
            if geo.top() > tope:
                break
            if block.isVisible():
                for nivel in range(self._guias_de(block)):
                    x = int(geo.left() + margen + nivel * separacion)
                    painter.drawLine(x, int(geo.top()), x, int(geo.bottom()))
            block = block.next()
        painter.end()

    def apply_colors(self, bg_color: str, fg_color: str, selection_color: str | None = None):
        """Aplica fondo del área de trabajo, color de letra y color de selección.
        El resaltado de sintaxis cambia solo según el fondo sea claro u oscuro."""
        self._bg_color = bg_color
        self._fg_color = fg_color
        if selection_color:
            self._sel_color = selection_color
        self.highlighter.set_dark(is_dark(bg_color))
        escala.estilo(self, f"""
            QPlainTextEdit {{
                background-color: {bg_color};
                color: {fg_color};
                border: none;
                selection-background-color: {self._sel_color};
                selection-color: {fg_color};
            }}
            {scrollbar_qss(fg_color)}
        """)
        self.line_number_area.update()
        self.highlight_current_line()

    def line_number_area_width(self):
        # como el gutter de VS Code: margen a la izquierda y espacio a la derecha
        # (donde VS Code pone los botones de plegado)
        digits = max(2, len(str(max(1, self.blockCount()))))
        return escala.px(18) + self.fontMetrics().horizontalAdvance("9") * digits + escala.px(22)

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height())
        )

    def highlight_current_line(self):
        # VS Code marca la línea actual con un borde gris (no con relleno);
        # se dibuja en paintEvent. Aquí solo se pide repintar.
        self.viewport().update()
        self.line_number_area.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        self._pintar_lineas_con_error(event)
        self._pintar_guias(event)
        if self.isReadOnly() or self.textCursor().hasSelection():
            return
        block = self.textCursor().block()
        geo = self.blockBoundingGeometry(block).translated(self.contentOffset())
        painter = QPainter(self.viewport())
        # #eeeeee sobre blanco (lineHighlightBorder de Light+), #282828 en oscuro
        pen = QPen(QColor(tint(self._bg_color, 7 if not is_dark(self._bg_color) else 30)), 2)
        painter.setPen(pen)
        painter.drawRect(QRectF(1, geo.top() + 1, self.viewport().width() - 2, geo.height() - 2))
        painter.end()

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(self._bg_color))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        # números de línea: los de VS Code Light (#6e7681, la actual #171184);
        # en fondos oscuros se derivan del color de letra
        if is_dark(self._bg_color):
            number_color = QColor(self._fg_color)
            number_color.setAlpha(120)
            active_color = QColor(self._fg_color)
        else:
            number_color, active_color = QColor("#6e7681"), QColor("#171184")
        current = self.textCursor().blockNumber()
        con_error = {cursor.block().blockNumber() for cursor, _ in self._marcas}

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                if block_number in con_error:
                    painter.setPen(QColor(ERROR_COLOR))
                else:
                    painter.setPen(active_color if block_number == current else number_color)
                painter.drawText(
                    0, int(top), self.line_number_area.width() - escala.px(22), self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight, number
                )
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1