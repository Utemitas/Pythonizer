from PyQt6.QtWidgets import QPlainTextEdit, QWidget
from PyQt6.QtGui import (
    QPainter, QColor, QFont, QSyntaxHighlighter, QTextCharFormat, QPen
)
from PyQt6.QtCore import Qt, QRect, QRectF, QSize, QRegularExpression

from ui.settings import is_dark, tint, scrollbar_qss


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

        font = QFont()
        font.setFamilies(EDITOR_FONTS)
        font.setPixelSize(EDITOR_FONT_PX)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))
        self.setCursorWidth(2)
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)

        self.update_line_number_area_width(0)
        self.highlight_current_line()

        self.highlighter = JavaHighlighter(self.document(), dark=is_dark(self._bg_color))
        self.apply_colors(self._bg_color, self._fg_color, self._sel_color)

    def apply_colors(self, bg_color: str, fg_color: str, selection_color: str | None = None):
        """Aplica fondo del área de trabajo, color de letra y color de selección.
        El resaltado de sintaxis cambia solo según el fondo sea claro u oscuro."""
        self._bg_color = bg_color
        self._fg_color = fg_color
        if selection_color:
            self._sel_color = selection_color
        self.highlighter.set_dark(is_dark(bg_color))
        self.setStyleSheet(f"""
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
        return 18 + self.fontMetrics().horizontalAdvance("9") * digits + 22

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

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(active_color if block_number == current else number_color)
                painter.drawText(
                    0, int(top), self.line_number_area.width() - 22, self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight, number
                )
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1