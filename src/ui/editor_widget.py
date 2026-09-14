from PyQt6.QtWidgets import QPlainTextEdit, QWidget, QTextEdit
from PyQt6.QtGui import (
    QPainter, QColor, QTextFormat, QFont, QSyntaxHighlighter,
    QTextCharFormat
)
from PyQt6.QtCore import Qt, QRect, QSize, QRegularExpression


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


class JavaHighlighter(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.rules = []

        kw_format = QTextCharFormat()
        kw_format.setForeground(QColor("#569cd6"))
        kw_format.setFontWeight(QFont.Weight.Bold)
        for kw in JAVA_KEYWORDS:
            pattern = QRegularExpression(r"\b" + kw + r"\b")
            self.rules.append((pattern, kw_format))

        # Tipos comunes (mayúscula inicial) - heurística simple
        type_format = QTextCharFormat()
        type_format.setForeground(QColor("#4ec9b0"))
        self.rules.append((QRegularExpression(r"\b[A-Z][A-Za-z0-9_]*\b"), type_format))

        # Strings
        string_format = QTextCharFormat()
        string_format.setForeground(QColor("#ce9178"))
        self.rules.append((QRegularExpression(r'"[^"\\]*(\\.[^"\\]*)*"'), string_format))
        self.rules.append((QRegularExpression(r"'[^'\\]*(\\.[^'\\]*)*'"), string_format))

        # Números
        number_format = QTextCharFormat()
        number_format.setForeground(QColor("#b5cea8"))
        self.rules.append((QRegularExpression(r"\b[0-9]+\.?[0-9]*[fFdDlL]?\b"), number_format))

        # Anotaciones @Override, etc.
        annotation_format = QTextCharFormat()
        annotation_format.setForeground(QColor("#dcdcaa"))
        self.rules.append((QRegularExpression(r"@\w+"), annotation_format))

        # Comentario de línea
        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor("#6a9955"))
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

        self._bg_color = "#1e1e1e"
        self._fg_color = "#d4d4d4"

        font = QFont("Consolas", 11)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.setTabStopDistance(4 * self.fontMetrics().horizontalAdvance(" "))

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)

        self.update_line_number_area_width(0)
        self.highlight_current_line()

        self.highlighter = JavaHighlighter(self.document())
        self.apply_colors(self._bg_color, self._fg_color)

    def apply_colors(self, bg_color: str, fg_color: str):
        """Aplica el color de fondo del área de trabajo y el color de letra."""
        self._bg_color = bg_color
        self._fg_color = fg_color
        self.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {bg_color};
                color: {fg_color};
                border: none;
                selection-background-color: #264f78;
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
            base = QColor(self._bg_color)
            # línea actual: un poco más clara/oscura que el fondo, según sea claro u oscuro
            if base.lightness() < 128:
                line_color = base.lighter(130)
            else:
                line_color = base.darker(110)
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
