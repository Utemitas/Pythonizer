"""
Splash de arranque:

1. Dos serpientes chicas (azul y amarilla) salen reptando de la taza de Java,
   como si fueran el vapor del café, y se van por arriba de la pantalla.
2. La taza se desvanece.
3. Las serpientes regresan, ya grandes, entrando por los lados; se enroscan
   y se acomodan hasta formar el logo de Python, que es como termina.

Cada serpiente avanza sobre un "camino" (QPainterPath) y su cuerpo sigue ese
camino, así se mueven como serpientes de verdad. Todo se dibuja con QPainter
(sin frames pre-renderizados), con bordes nítidos a cualquier escala.
Emite ``animationFinished`` al terminar.
"""

import math

from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QFont, QPen, QPainterPath, QPolygonF
from PyQt6.QtCore import Qt, QTimer, QElapsedTimer, pyqtSignal, QPointF, QRectF

from ui.logo import python_logo, LOGO_BLUE, LOGO_YELLOW, LOGO_SIZE
from ui.settings import ACCENT, BORDER, MUTED_TEXT

WIDTH, HEIGHT = 420, 360
BG = QColor("#ffffff")
TEXT = QColor("#3b3b3b")
JAVA_BLUE = QColor("#5382a1")

# La escena se dibuja en unidades de 200 x 200, escaladas al widget.
SCENE_SCALE = 1.4
SCENE_OFFSET = QPointF((WIDTH - 200 * SCENE_SCALE) / 2, 8)

LOGO_SCALE = 1.1
LOGO_CENTER = QPointF(100, 88)          # centro del logo final, en la escena
LOGO_PIVOT = QPointF(55.6, 56.2)        # centro de simetría del logo (unidades del SVG)

RIM_Y = 121                             # boca de la taza
SIDE_POINTS = 90                        # puntos por lado del contorno (cola→cabeza)

SMALL_LENGTH, SMALL_WIDTH = 70.0, 10.0  # serpientes que salen de la taza
BIG_WIDTH = 24.0 * LOGO_SCALE           # grosor de cada mitad del logo

# Línea de tiempo (ms)
T_CUP_IN = (0, 400)
T_LEAVE = (250, 1750)                   # las chicas salen de la taza y se van
T_CUP_OUT = (1650, 2300)
T_ARRIVE = ((1850, 3350), (1950, 3450))  # azul, amarilla: regresan grandes
T_SETTLE = (3400, 3800)                 # el cuerpo se ajusta a la forma exacta del logo
T_TITLE = (3700, 4300)
T_TOTAL = 5000


# ---------------------------------------------------------------------- #
# utilidades

def _progress(t: float, span: tuple[int, int]) -> float:
    a, b = span
    return min(1.0, max(0.0, (t - a) / (b - a)))


def _ease_out(x: float) -> float:
    return 1 - (1 - x) ** 3


def _ease_in_out(x: float) -> float:
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def _lerp(a: QPointF, b: QPointF, k: float) -> QPointF:
    return QPointF(a.x() + (b.x() - a.x()) * k, a.y() + (b.y() - a.y()) * k)


def _rotate(p: QPointF, center: QPointF, degrees: float) -> QPointF:
    rad = math.radians(degrees)
    c, s = math.cos(rad), math.sin(rad)
    dx, dy = p.x() - center.x(), p.y() - center.y()
    return QPointF(center.x() + dx * c - dy * s, center.y() + dx * s + dy * c)


def _resample(points: list[QPointF], n: int) -> list[QPointF]:
    """n puntos equiespaciados (por longitud de arco) sobre una polilínea."""
    acc = [0.0]
    for a, b in zip(points, points[1:]):
        acc.append(acc[-1] + math.hypot(b.x() - a.x(), b.y() - a.y()))
    total = acc[-1] or 1.0
    out, j = [], 0
    for k in range(n):
        target = total * k / (n - 1)
        while j < len(acc) - 2 and acc[j + 1] < target:
            j += 1
        seg = acc[j + 1] - acc[j] or 1.0
        out.append(_lerp(points[j], points[j + 1], (target - acc[j]) / seg))
    return out


def _to_scene(p: QPointF) -> QPointF:
    """Unidades del SVG del logo → escena."""
    origin = LOGO_CENTER - QPointF(LOGO_SIZE / 2, LOGO_SIZE / 2) * LOGO_SCALE
    return QPointF(origin.x() + p.x() * LOGO_SCALE, origin.y() + p.y() * LOGO_SCALE)


class _Track:
    """Camino por el que repta una serpiente, muestreado por longitud de arco.
    Fuera de [0, longitud] se prolonga en línea recta (para entrar y salir de
    la pantalla sin cortes)."""

    STEP = 0.5

    def __init__(self, path: QPainterPath):
        self.length = path.length()
        n = max(2, int(self.length / self.STEP))
        self._pts = [path.pointAtPercent(path.percentAtLength(self.length * k / n)) for k in range(n + 1)]
        self._step = self.length / n
        self._t0 = self._unit(self._pts[1] - self._pts[0])
        self._t1 = self._unit(self._pts[-1] - self._pts[-2])

    @staticmethod
    def _unit(v: QPointF) -> QPointF:
        norm = math.hypot(v.x(), v.y()) or 1.0
        return QPointF(v.x() / norm, v.y() / norm)

    def point(self, a: float) -> QPointF:
        if a <= 0:
            return self._pts[0] + self._t0 * a
        if a >= self.length:
            return self._pts[-1] + self._t1 * (a - self.length)
        k = a / self._step
        i = min(int(k), len(self._pts) - 2)
        return _lerp(self._pts[i], self._pts[i + 1], k - i)


def _body(track: _Track, head: float, length: float, profile, wave_amp: float, wave_len: float):
    """Contorno de una serpiente cuya cabeza está en la posición ``head`` del
    camino y cuyo cuerpo ocupa los ``length`` anteriores. La ondulación está
    fija en el camino, así el cuerpo "pasa" por las curvas como al reptar.
    Devuelve (contorno: lado izq. cola→cabeza + lado der. cabeza→cola, ojo,
    línea central)."""
    spine = []
    for i in range(SIDE_POINTS):
        s = i / (SIDE_POINTS - 1)
        spine.append(track.point(head - length * (1 - s)))

    left, right, centers = [], [], []
    for i, p in enumerate(spine):
        s = i / (SIDE_POINTS - 1)
        a = spine[max(0, i - 1)]
        b = spine[min(len(spine) - 1, i + 1)]
        tx, ty = b.x() - a.x(), b.y() - a.y()
        norm = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / norm, tx / norm
        arc = head - length * (1 - s)
        off = wave_amp * math.sin(2 * math.pi * arc / wave_len)
        c = QPointF(p.x() + nx * off, p.y() + ny * off)
        half = profile(s) / 2
        centers.append(c)
        left.append(QPointF(c.x() + nx * half, c.y() + ny * half))
        right.append(QPointF(c.x() - nx * half, c.y() - ny * half))

    k = int((SIDE_POINTS - 1) * 0.88)
    eye = _lerp(centers[k], left[k], 0.3)
    return left + right[::-1], eye, centers


def _small_profile(s: float) -> float:
    # cola delgada, cuerpo que engorda y cabeza redondeada
    taper = 0.35 + 0.65 * min(1.0, s / 0.75)
    cap = math.sqrt(max(0.0, 1 - max(0.0, (s - 0.84) / 0.16) ** 2))
    return SMALL_WIDTH * taper * cap


def _big_profile_for(length: float):
    """Grosor constante (como el logo) con puntas redondeadas."""
    c = (BIG_WIDTH / 2) / length

    def profile(s: float) -> float:
        head = math.sqrt(max(0.0, 1 - max(0.0, (s - (1 - c)) / c) ** 2))
        tail = math.sqrt(max(0.0, 1 - max(0.0, (c - s) / c) ** 2))
        return BIG_WIDTH * head * tail
    return profile


def _logo_target(shape, reference: list[QPointF]):
    """Contorno de la mitad del logo con el mismo número de puntos que la
    serpiente y emparejado punto a punto: cola↔cola, cabeza↔cabeza, y cada
    lado con el lado que le queda más cerca (``reference``)."""
    dense = [_to_scene(shape.outline.pointAtPercent(k / 1200)) for k in range(1200)]
    head, tail = _to_scene(shape.head), _to_scene(shape.tail)

    def nearest(q):
        return min(range(len(dense)), key=lambda i: (dense[i].x() - q.x()) ** 2 + (dense[i].y() - q.y()) ** 2)

    ih, it = nearest(head), nearest(tail)

    def arc(i0, i1):  # de i0 a i1 avanzando (con vuelta)
        n = (i1 - i0) % len(dense)
        return [dense[(i0 + k) % len(dense)] for k in range(n + 1)]

    side_a = _resample(arc(it, ih), SIDE_POINTS)          # cola → cabeza
    side_b = _resample(arc(ih, it), SIDE_POINTS)          # cabeza → cola
    opt1 = side_a + side_b
    opt2 = side_b[::-1] + side_a[::-1]

    def cost(poly):
        return sum((p.x() - q.x()) ** 2 + (p.y() - q.y()) ** 2 for p, q in zip(poly, reference))

    return min((opt1, opt2), key=cost)


# ---------------------------------------------------------------------- #
# caminos

def _path(start, *segments) -> QPainterPath:
    """segments: tuplas de 1 punto (línea), 2 (cuadrática) o 3 (cúbica)."""
    path = QPainterPath(QPointF(*start))
    for seg in segments:
        pts = [QPointF(*p) for p in seg]
        if len(pts) == 1:
            path.lineTo(pts[0])
        elif len(pts) == 2:
            path.quadTo(*pts)
        else:
            path.cubicTo(*pts)
    return path


def _small_tracks() -> list[_Track]:
    """De dentro de la taza hacia arriba y fuera de la pantalla: la azul casi
    recta hacia arriba, la amarilla se abre hacia la esquina superior derecha."""
    blue = _path((90, RIM_Y + 45), [(90, RIM_Y)],
                 [(90, 92), (78, 72), (86, 48)], [(94, 22), (82, -5), (78, -70)])
    yellow = _path((110, RIM_Y + 45), [(110, RIM_Y)],
                   [(110, 96), (120, 82), (132, 64)], [(146, 42), (178, 22), (250, -12)])
    return [_Track(blue), _Track(yellow)]


# Línea central de la serpiente azul del logo (unidades del SVG), de la cola
# (abajo a la izquierda) a la cabeza (barra de arriba, junto al ojo).
# Las vueltas tienen radio > medio grosor para que el borde interno no se doble.
_BLUE_SPINE = [
    ((13.6, 72),), ((13.6, 56),), ((13.6, 41.5), (28, 41.5)), ((55, 41.5),),
    ((69, 41.5), (69, 27.5)), ((69, 13.5), (55, 13.5)), ((40, 13.5),),
]


def _big_tracks() -> list[tuple[_Track, float]]:
    """(camino, longitud del cuerpo) de las serpientes grandes: entran desde
    fuera de la pantalla y terminan recorriendo la línea central de su mitad
    del logo, así al llegar el cuerpo ya queda acomodado en su lugar.
    La amarilla es la azul girada 180°: entra por la derecha en vez de la izquierda."""
    tracks = []
    for spin in (0, 180):
        def logo_pt(p, spin=spin):
            return _to_scene(_rotate(QPointF(*p), LOGO_PIVOT, spin))

        tail = logo_pt(_BLUE_SPINE[0][0])
        entry = _rotate(QPointF(-170, 165), LOGO_CENTER, spin)
        below = _rotate(QPointF(0, 1), QPointF(0, 0), spin)  # llega a la cola desde "abajo"
        path = QPainterPath(entry)
        path.cubicTo(_lerp(entry, tail, 0.55) + below * 25, tail + below * 60, tail)

        spine = QPainterPath(tail)
        for seg in _BLUE_SPINE[1:]:
            pts = [logo_pt(q) for q in seg]
            for target in (path, spine):
                if len(pts) == 1:
                    target.lineTo(pts[0])
                else:
                    target.quadTo(*pts)
        tracks.append((_Track(path), spine.length()))
    return tracks


# ---------------------------------------------------------------------- #

class SplashScreen(QWidget):
    animationFinished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedSize(WIDTH, HEIGHT)
        self._center_on_screen()

        self._shapes = python_logo()
        self._small = _small_tracks()
        self._big = _big_tracks()

        # contornos exactos del logo, emparejados con la serpiente grande ya en reposo
        self._targets = []
        for (track, length), shape in zip(self._big, self._shapes):
            rest, _, _ = _body(track, track.length, length, _big_profile_for(length), 0.0, 1.0)
            self._targets.append(_logo_target(shape, rest))

        self._t = 0.0
        self._finished = False
        self._clock = QElapsedTimer()
        self._clock.start()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(16)

    # ------------------------------------------------------------------ #

    def _center_on_screen(self):
        screen = self.screen().availableGeometry()
        self.move(
            screen.center().x() - self.width() // 2,
            screen.center().y() - self.height() // 2,
        )

    def _tick(self):
        self._t = float(self._clock.elapsed())
        self.update()
        if self._t >= T_TOTAL and not self._finished:
            self._finished = True
            self.timer.stop()
            self.animationFinished.emit()

    # ------------------------------------------------------------------ #
    # dibujo

    def paintEvent(self, event):
        t = self._t
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # fondo blanco, esquinas rectas y borde fino (como los paneles de VS Code)
        p.fillRect(self.rect(), BG)
        p.setPen(QPen(QColor(BORDER), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(0.5, 0.5, WIDTH - 1, HEIGHT - 1))

        p.save()
        p.setClipRect(QRectF(1, 1, WIDTH - 2, HEIGHT - 2))
        p.translate(SCENE_OFFSET)
        p.scale(SCENE_SCALE, SCENE_SCALE)
        self._paint_small_snakes(p, t)
        self._paint_cup(p, t)
        self._paint_big_snakes(p, t)
        p.restore()

        self._paint_texts(p, t)
        self._paint_progress(p, t)
        p.end()

    @staticmethod
    def _fill_snake(p: QPainter, outline, eye, eye_r, color):
        body = QPainterPath()
        body.addPolygon(QPolygonF(outline))
        body.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawPath(body)
        p.setBrush(BG)
        p.drawEllipse(eye, eye_r, eye_r)

    def _paint_small_snakes(self, p: QPainter, t: float):
        k = _progress(t, T_LEAVE)
        if k <= 0 or k >= 1:
            return
        p.save()
        # lo que sigue dentro de la taza no se ve
        p.setClipRect(QRectF(-200, -200, 600, RIM_Y + 203), Qt.ClipOperation.IntersectClip)
        for track, color in zip(self._small, (LOGO_BLUE, LOGO_YELLOW)):
            # la cabeza empieza justo bajo el borde y sigue hasta que la cola sale de la pantalla
            head = 40 + (track.length + SMALL_LENGTH - 40) * (k ** 1.25)
            outline, eye, _ = _body(track, head, SMALL_LENGTH, _small_profile, 2.5, 34)
            self._fill_snake(p, outline, eye, 1.5, color)
        p.restore()

    def _paint_big_snakes(self, p: QPainter, t: float):
        settle = _ease_in_out(_progress(t, T_SETTLE))
        if settle >= 1:
            # final: el logo exacto (las curvas del SVG, no el polígono)
            for shape, color in zip(self._shapes, (LOGO_BLUE, LOGO_YELLOW)):
                p.save()
                p.translate(_to_scene(QPointF(0, 0)))
                p.scale(LOGO_SCALE, LOGO_SCALE)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.drawPath(shape.outline)
                p.setBrush(BG)
                p.drawEllipse(shape.eye_center, shape.eye_radius, shape.eye_radius)
                p.restore()
            return

        for idx, ((track, length), shape) in enumerate(zip(self._big, self._shapes)):
            k = _progress(t, T_ARRIVE[idx])
            if k <= 0:
                continue
            travel = _ease_out(k)
            head = track.length * travel   # al empezar todo el cuerpo está fuera de pantalla
            wave = 7.0 * (1 - travel) ** 1.5  # ondula al llegar y se estira al acomodarse
            outline, eye, centers = _body(track, head, length, _big_profile_for(length), wave, 80)
            color = LOGO_BLUE if idx == 0 else LOGO_YELLOW
            eye_r = shape.eye_radius * LOGO_SCALE

            if settle <= 0:
                # grosor constante: un trazo con puntas redondas sobre la línea
                # central da bordes limpios incluso en las vueltas cerradas
                spine = QPainterPath(centers[0])
                for c in centers[1:]:
                    spine.lineTo(c)
                pen = QPen(QColor(color), BIG_WIDTH)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(spine)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(BG)
                p.drawEllipse(eye, eye_r, eye_r)
                continue

            # se ajusta del tubo a la forma exacta de su mitad del logo
            outline = [_lerp(a, b, settle) for a, b in zip(outline, self._targets[idx])]
            eye = _lerp(eye, _to_scene(shape.eye_center), settle)
            self._fill_snake(p, outline, eye, eye_r, color)

    def _paint_cup(self, p: QPainter, t: float):
        opacity = _ease_out(_progress(t, T_CUP_IN)) * (1 - _ease_in_out(_progress(t, T_CUP_OUT)))
        if opacity <= 0:
            return
        sink = 6 * (1 - _ease_out(_progress(t, T_CUP_IN))) + 10 * _ease_in_out(_progress(t, T_CUP_OUT))

        p.save()
        p.setOpacity(opacity)
        p.translate(0, sink)
        p.setBrush(Qt.BrushStyle.NoBrush)

        def band(width, *pts):
            path = QPainterPath(QPointF(*pts[0]))
            if len(pts) == 3:
                path.quadTo(QPointF(*pts[1]), QPointF(*pts[2]))
            else:
                path.cubicTo(QPointF(*pts[1]), QPointF(*pts[2]), QPointF(*pts[3]))
            pen = QPen(JAVA_BLUE, width)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawPath(path)

        # taza a base de franjas, al estilo del logo de Java
        band(7.0, (64, RIM_Y), (100, RIM_Y + 13), (136, RIM_Y))                 # borde
        band(6.5, (72, RIM_Y + 17), (100, RIM_Y + 27), (128, RIM_Y + 17))       # cuerpo
        band(6.0, (78, RIM_Y + 32), (100, RIM_Y + 40), (122, RIM_Y + 32))       # cuerpo
        band(5.5, (136, RIM_Y + 2), (156, RIM_Y + 2), (154, RIM_Y + 26), (128, RIM_Y + 34))  # asa
        band(6.0, (54, RIM_Y + 46), (100, RIM_Y + 64), (148, RIM_Y + 44))       # plato
        band(4.0, (70, RIM_Y + 60), (104, RIM_Y + 70), (138, RIM_Y + 57))       # sombra del plato
        p.restore()

    def _paint_texts(self, p: QPainter, t: float):
        k = _ease_out(_progress(t, T_TITLE))
        if k > 0:
            rise = 8 * (1 - k)
            p.setOpacity(k)
            p.setPen(TEXT)
            title = QFont()
            title.setPixelSize(24)
            title.setWeight(QFont.Weight.DemiBold)
            p.setFont(title)
            p.drawText(QRectF(0, 248 + rise, WIDTH, 34), Qt.AlignmentFlag.AlignCenter, "Pythonizer")

            sub = QFont()
            sub.setPixelSize(13)
            p.setFont(sub)
            p.setPen(QColor(MUTED_TEXT))
            p.drawText(QRectF(0, 282 + rise, WIDTH, 20), Qt.AlignmentFlag.AlignCenter,
                       "Java  →  Python")
            p.setOpacity(1.0)

        status = QFont()
        status.setPixelSize(12)
        p.setFont(status)
        p.setPen(QColor(MUTED_TEXT))
        p.drawText(QRectF(14, HEIGHT - 30, WIDTH - 28, 18),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "Cargando…")

    def _paint_progress(self, p: QPainter, t: float):
        # barra de progreso fina de VS Code, pegada al borde inferior
        k = min(1.0, t / T_TOTAL)
        p.fillRect(QRectF(1, HEIGHT - 3, (WIDTH - 2) * k, 2), QColor(ACCENT))
