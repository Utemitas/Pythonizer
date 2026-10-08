from PyQt6.QtWidgets import QPlainTextEdit, QWidget, QTextEdit
from PyQt6.QtGui import (
    QPainter, QColor, QTextFormat, QFont, QSyntaxHighlighter,
    QTextCharFormat
)
from PyQt6.QtCore import Qt, QRect, QSize, QRegularExpression

from ui.settings import is_dark, tint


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


# Paletas de resaltado: la oscura es la de VS Code Dark+, la clara la de Light+
# (los colores pastel del tema oscuro casi no se ven sobre fondo blanco).
DARK_SYNTAX = {
    "keyword": "#569cd6", "type": "#4ec9b0", "string": "#ce9178",
    "number": "#b5cea8", "annotation": "#dcdcaa", "comment": "#6a9955",
}
LIGHT_SYNTAX = {
    "keyword": "#0000ff", "type": "#267f99", "string": "#a31515",
    "number": "#098658", "annotation": "#795e26", "comment": "#008000",
}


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

        kw_format = QTextCharFormat()
        kw_format.setForeground(QColor(pal["keyword"]))
        kw_format.setFontWeight(QFont.Weight.Bold)
        for kw in JAVA_KEYWORDS:
            pattern = QRegularExpression(r"\b" + kw + r"\b")
            self.rules.append((pattern, kw_format))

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

        font = QFont("Consolas", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))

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
        """)
        self.line_number_area.update()
        self.highlight_current_line()

    def line_number_area_width(self):
        digits = max(1, len(str(max(1, self.blockCount()))))
        space = 10 + self.fontMetrics().horizontalAdvance("9") * digits
        return space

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
        extra_selections = []
        if not self.isReadOnly():
            selection = QTextEdit.ExtraSelection()
            # línea actual: un tono apenas distinto al fondo (más claro u oscuro)
            line_color = QColor(tint(self._bg_color, 6 if not is_dark(self._bg_color) else 30))
            selection.format.setBackground(line_color)
            selection.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            selection.cursor = self.textCursor()
            selection.cursor.clearSelection()
            extra_selections.append(selection)
        self.setExtraSelections(extra_selections)

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(self._bg_color))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        # color de los números de línea: derivado del color de letra, algo atenuado
        number_color = QColor(self._fg_color)
        number_color.setAlpha(140)

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(number_color)
                painter.drawText(
                    0, int(top), self.line_number_area.width() - 6, self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight, number
                )
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1