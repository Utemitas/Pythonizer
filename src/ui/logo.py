"""
Formas vectoriales del logo de Python (las dos serpientes), sacadas del SVG
oficial (viewBox ~110 x 110). Las usan el splash (animación taza → logo) y la
marca de agua del editor cuando no hay archivos abiertos.

    azul, amarilla = python_logo()
    azul.outline      # QPainterPath del cuerpo (sin el ojo)
    azul.eye_center   # QPointF del centro del ojo
    azul.head, azul.tail  # puntas del cuerpo (para emparejar con la serpiente animada)
"""

import re
from dataclasses import dataclass

from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QPainterPath

LOGO_SIZE = 110.0
LOGO_BLUE = "#3776ab"
LOGO_YELLOW = "#ffd43b"

_BLUE_D = (
    "M 54.918785,9.1927421e-4 C 50.335132,0.02221727 45.957846,0.41313697 42.106285,1.0946693 "
    "30.760069,3.0991731 28.700036,7.2947714 28.700035,15.032169 v 10.21875 h 26.8125 v 3.40625 "
    "h -26.8125 -10.0625 c -7.792459,0 -14.6157588,4.683717 -16.7499998,13.59375 -2.46181998,10.212966 "
    "-2.57101508,16.586023 0,27.25 1.9059283,7.937852 6.4575432,13.593748 14.2499998,13.59375 h 9.21875 "
    "v -12.25 c 0,-8.849902 7.657144,-16.656248 16.75,-16.65625 h 26.78125 c 7.454951,0 13.406253,-6.138164 "
    "13.40625,-13.625 v -25.53125 c 0,-7.2663386 -6.12998,-12.7247771 -13.40625,-13.9374997 "
    "C 64.281548,0.32794397 59.502438,-0.02037903 54.918785,9.1927421e-4 Z "
    "m -14.5,8.21875012579 c 2.769547,0 5.03125,2.2986456 5.03125,5.1249996 -2e-6,2.816336 "
    "-2.261703,5.09375 -5.03125,5.09375 -2.779476,-1e-6 -5.03125,-2.277415 -5.03125,-5.09375 "
    "-10e-7,-2.826353 2.251774,-5.1249996 5.03125,-5.1249996 z"
)
_YELLOW_D = (
    "M 85.637535,28.657169 v 11.90625 c 0,9.230755 -7.825895,16.999999 -16.75,17 h -26.78125 "
    "c -7.335833,0 -13.406249,6.278483 -13.40625,13.625 v 25.531247 c 0,7.266344 6.318588,11.540324 "
    "13.40625,13.625004 8.487331,2.49561 16.626237,2.94663 26.78125,0 6.750155,-1.95439 13.406253,-5.88761 "
    "13.40625,-13.625004 V 86.500919 h -26.78125 v -3.40625 h 26.78125 13.406254 c 7.792461,0 "
    "10.696251,-5.435408 13.406241,-13.59375 2.79933,-8.398886 2.68022,-16.475776 0,-27.25 "
    "-1.92578,-7.757441 -5.60387,-13.59375 -13.406241,-13.59375 z "
    "m -15.0625,64.65625 c 2.779478,3e-6 5.03125,2.277417 5.03125,5.093747 -2e-6,2.826354 "
    "-2.251775,5.125004 -5.03125,5.125004 -2.76955,0 -5.03125,-2.29865 -5.03125,-5.125004 "
    "2e-6,-2.81633 2.261697,-5.093747 5.03125,-5.093747 z"
)

_TOKEN = re.compile(r"[MmLlHhVvCcZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def _parse_svg_path(d: str) -> list[QPainterPath]:
    """Mini parser de 'd' de SVG (M L H V C Z, absolutos y relativos).
    Devuelve un QPainterPath por subtrazo."""
    tokens = _TOKEN.findall(d)
    paths: list[QPainterPath] = []
    path = None
    cmd = ""
    x = y = 0.0
    start = (0.0, 0.0)
    i = 0

    def num():
        nonlocal i
        i += 1
        return float(tokens[i - 1])

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                path.closeSubpath()
                x, y = start
                continue
        rel = cmd.islower()
        c = cmd.upper()
        if c == "M":
            dx, dy = num(), num()
            x, y = (x + dx, y + dy) if rel else (dx, dy)
            path = QPainterPath(QPointF(x, y))
            paths.append(path)
            start = (x, y)
            cmd = "l" if rel else "L"  # pares extra después de M son líneas
        elif c == "L":
            dx, dy = num(), num()
            x, y = (x + dx, y + dy) if rel else (dx, dy)
            path.lineTo(x, y)
        elif c == "H":
            v = num()
            x = x + v if rel else v
            path.lineTo(x, y)
        elif c == "V":
            v = num()
            y = y + v if rel else v
            path.lineTo(x, y)
        elif c == "C":
            pts = [num() for _ in range(6)]
            if rel:
                pts = [p + (x if k % 2 == 0 else y) for k, p in enumerate(pts)]
            path.cubicTo(*pts)
            x, y = pts[4], pts[5]
    return paths


@dataclass
class SnakeShape:
    outline: QPainterPath   # cuerpo, sin el ojo
    eye_center: QPointF
    eye_radius: float
    head: QPointF           # punta de la cabeza (lado del ojo)
    tail: QPointF           # punta de la cola


def python_logo() -> tuple[SnakeShape, SnakeShape]:
    """(serpiente azul, serpiente amarilla) en coordenadas 0..110."""
    shapes = []
    # cabeza = extremo de la barra con el ojo; cola = el extremo plano opuesto
    ends = {
        "blue": (QPointF(28.7, 20.0), QPointF(13.8, 83.1)),
        "yellow": (QPointF(85.6, 89.9), QPointF(97.2, 28.6)),
    }
    for key, d in (("blue", _BLUE_D), ("yellow", _YELLOW_D)):
        outline, eye = _parse_svg_path(d)
        r = eye.boundingRect()
        head, tail = ends[key]
        shapes.append(SnakeShape(outline, r.center(), r.width() / 2, head, tail))
    return shapes[0], shapes[1]


def python_logo_path() -> QPainterPath:
    """Logo completo (ambas serpientes, con los ojos como huecos)."""
    full = QPainterPath()
    for d in (_BLUE_D, _YELLOW_D):
        for sub in _parse_svg_path(d):
            full.addPath(sub)
    return full
