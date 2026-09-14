import os
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont, QPen
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QRectF

FRAMES_DIR = os.path.join(os.path.dirname(__file__), "..", "resources", "frames")
FPS = 30
WIDTH, HEIGHT = 420, 360


class SplashScreen(QWidget):
    animationFinished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(WIDTH, HEIGHT)
        self._center_on_screen()

        self._frames: list[QPixmap] = self._load_frames()
        self._frame_index = 0
        self._placeholder_angle = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.image_label = QLabel()
        self.image_label.setFixedSize(WIDTH, HEIGHT - 40)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.image_label)

        self.status_label = QLabel("Cargando…")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(
            "color: #d4d4d4; font-family: Consolas, monospace; font-size: 12px;"
        )
        layout.addWidget(self.status_label)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._advance_frame)
        self.timer.start(int(1000 / FPS))

    # ------------------------------------------------------------------ #

    def _center_on_screen(self):
        screen = self.screen().availableGeometry()
        self.move(
            screen.center().x() - self.width() // 2,
            screen.center().y() - self.height() // 2,
        )

    def _load_frames(self) -> list[QPixmap]:
        if not os.path.isdir(FRAMES_DIR):
            return []
        names = sorted(
            f for f in os.listdir(FRAMES_DIR)
            if f.lower().endswith((".png", ".jpg", ".jpeg"))
        )
        pixmaps = [QPixmap(os.path.join(FRAMES_DIR, n)) for n in names]
        return [p for p in pixmaps if not p.isNull()]

    def _advance_frame(self):
        if self._frames:
            pix = self._frames[self._frame_index]
            self.image_label.setPixmap(
                pix.scaled(
                    WIDTH, HEIGHT - 40,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            self._frame_index += 1
            if self._frame_index >= len(self._frames):
                self._frame_index = 0
                self.timer.stop()
                self.animationFinished.emit()
        else:
            # Placeholder procedural: no bloquea el desarrollo de la UI
            # mientras aún no existen los frames definitivos.
            self.image_label.setPixmap(self._draw_placeholder_frame())
            self._placeholder_angle = (self._placeholder_angle + 6) % 360
            if self._placeholder_angle == 0:
                self._frame_index += 1
                if self._frame_index > 1:  # ~2 vueltas y avisamos que "terminó"
                    self.timer.stop()
                    self.animationFinished.emit()

    def _draw_placeholder_frame(self) -> QPixmap:
        pix = QPixmap(WIDTH, HEIGHT - 40)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cx, cy, r = WIDTH // 2, (HEIGHT - 40) // 2, 60

        # Anillo girando (placeholder de "transformación")
        # Por si no hay frames
        pen = QPen(QColor("#f7df1e"))  # amarillo Java-ish
        pen.setWidth(6)
        painter.setPen(pen)
        painter.drawArc(
            QRectF(cx - r, cy - r, 2 * r, 2 * r),
            self._placeholder_angle * 16, 270 * 16
        )

        pen2 = QPen(QColor("#3776ab"))  # azul Python
        pen2.setWidth(6)
        painter.setPen(pen2)
        painter.drawArc(
            QRectF(cx - r, cy - r, 2 * r, 2 * r),
            (self._placeholder_angle + 180) * 16, 270 * 16
        )

        painter.setPen(QColor("#d4d4d4"))
        painter.setFont(QFont("Consolas", 10))
        painter.drawText(
            QRectF(0, cy + r + 20, WIDTH, 30),
            Qt.AlignmentFlag.AlignCenter,
            "Placeholder",
        )
        painter.end()
        return pix

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(30, 30, 30, 235))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 12, 12)
