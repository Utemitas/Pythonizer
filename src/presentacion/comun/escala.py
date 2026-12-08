"""
Zoom de toda la interfaz (letra, widgets, iconos y tablas).

Los tamaños se escriben como al 100 % y se pasan por aquí:

    escala.px(35)                      un número suelto
    escala.estilo(widget, qss)         hoja de estilos: escala sus "NNpx"
    escala.seguir(widget, ajuste)      ``ajuste()`` ahora y en cada cambio de zoom

``seguir`` y ``estilo`` olvidan el ajuste cuando el widget se destruye.

El widget que se pasa a ``seguir`` debe tener quien lo sostenga (un atributo o un
padre estable). Si es un envoltorio pasajero (``table.horizontalHeader()``) o un
widget que solo guarda Qt a través de uno (los botones de ``setTabButton``),
Python lo recoge: el ajuste se pierde y sus señales pueden cerrar la app.
"""

import atexit
import re

from PyQt6.QtCore import QEvent, QObject, Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication, QToolTip

from presentacion.comun.settings import AppSettings

NIVELES = (0.5, 0.67, 0.75, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
_MUESCA = 120          # angleDelta de un paso de la ruedita
_MEDIDA = re.compile(r"(?<![\w#.])(\d+(?:\.\d+)?)px\b")


class _Avisos(QObject):
    cambiada = pyqtSignal(float)          # cuánto creció respecto al zoom anterior


avisos = _Avisos()
_factor = 1.0
_fuente_base = None
_rueda = None


def factor() -> float:
    return _factor


def px(medida: float) -> int:
    """``medida`` en píxeles al zoom actual; lo que no es cero no desaparece."""
    if not medida:
        return 0
    escalada = max(1, int(abs(medida) * _factor + 0.5))
    return escalada if medida > 0 else -escalada


def qss(hoja: str) -> str:
    """La hoja de estilos con sus medidas escaladas. Los bordes de 1px se
    quedan igual para que sigan nítidos."""
    def cambiar(hallado):
        medida = float(hallado.group(1))
        return hallado.group(0) if medida <= 1 else f"{px(medida)}px"
    return _MEDIDA.sub(cambiar, hoja)


def _nivel_cercano(valor: float) -> float:
    return min(NIVELES, key=lambda nivel: abs(nivel - valor))


def fijar(valor: float, *, guardar: bool = True) -> None:
    global _factor
    nuevo = _nivel_cercano(valor)
    razon = nuevo / _factor
    _factor = nuevo
    _aplicar_fuente()
    if guardar:
        AppSettings().set_zoom(nuevo)
    if razon != 1:
        avisos.cambiada.emit(razon)


def cambiar(pasos: int) -> None:
    """Sube (``pasos`` > 0) o baja niveles de zoom."""
    i = NIVELES.index(_factor) + pasos
    fijar(NIVELES[max(0, min(len(NIVELES) - 1, i))])


def _aplicar_fuente() -> None:
    """La letra de todo lo que no la fija en su hoja de estilos."""
    global _fuente_base
    app = QApplication.instance()
    if app is None:
        return
    if _fuente_base is None:
        if _factor == 1.0:
            return                        # sin zoom no se toca la del sistema
        _fuente_base = QFont(app.font())
    fuente = QFont(_fuente_base)
    if fuente.pointSizeF() > 0:
        fuente.setPointSizeF(fuente.pointSizeF() * _factor)
    else:
        fuente.setPixelSize(px(fuente.pixelSize()))
    app.setFont(fuente)
    QToolTip.setFont(fuente)


class _Seguidor(QObject):
    """Hijo del widget: al destruirse con él, se desconecta solo."""

    def __init__(self, dueno: QObject, ajuste):
        super().__init__(dueno)
        self._ajuste = ajuste
        avisos.cambiada.connect(self.aplicar)

    def aplicar(self, _razon=None):
        self._ajuste()


def seguir(dueno: QObject, ajuste) -> None:
    ajuste()
    _Seguidor(dueno, ajuste)


def estilo(widget, hoja: str) -> None:
    """Como ``widget.setStyleSheet``, pero la hoja sigue al zoom."""
    nuevo = not hasattr(widget, "_hoja_base")
    widget._hoja_base = hoja
    if nuevo:
        seguir(widget, lambda: widget.setStyleSheet(qss(widget._hoja_base)))
    else:
        widget.setStyleSheet(qss(hoja))


def estilo_base(widget) -> str:
    """La hoja puesta con ``estilo``, sin escalar."""
    return getattr(widget, "_hoja_base", "")


class _Rueda(QObject):
    """Ctrl + ruedita (o dos dedos en el touchpad) en cualquier ventana."""

    def __init__(self, parent):
        super().__init__(parent)
        self._giro = 0

    def eventFilter(self, obj, event):
        if event.type() != QEvent.Type.Wheel:
            return False
        if not event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self._giro = 0
            return False
        # el touchpad manda muchos giros diminutos: se juntan hasta una muesca
        self._giro += event.angleDelta().y()
        pasos = int(self._giro / _MUESCA)
        if pasos:
            self._giro -= pasos * _MUESCA
            cambiar(pasos)
        event.accept()
        return True


def instalar() -> None:
    global _rueda
    app = QApplication.instance()
    if _rueda is None:
        _rueda = _Rueda(app)
        app.installEventFilter(_rueda)
        app.aboutToQuit.connect(_desinstalar)
        atexit.register(_desinstalar)


def _desinstalar() -> None:
    """Quita el filtro al terminar: si sigue puesto cuando PyQt destruye los
    objetos de Qt, se ejecuta a media destrucción y el proceso muere con SIGSEGV."""
    global _rueda
    app = QApplication.instance()
    if app is not None and _rueda is not None:
        app.removeEventFilter(_rueda)
    _rueda = None
