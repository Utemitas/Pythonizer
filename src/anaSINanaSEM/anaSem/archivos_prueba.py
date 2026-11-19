"""
Archivos relacionados de una prueba semántica (en una misma carpeta).

Se reconocen dos convenciones de nombres (sin importar mayúsculas):

    repositorio:  G1.txt          AccionesG1.txt   P1G1.txt, P2G1.txt, ...
    asignación:   gramaticaE.txt  accionesE.txt    codigoE1.txt, codigoE2.txt, ...

A partir de cualquiera de los tres archivos se encuentran los otros dos.
"""

import os
import re
from dataclasses import dataclass, field
from typing import List, Optional

_PATRONES = [
    ("acciones", re.compile(r"acciones(?P<clave>.+)", re.IGNORECASE)),
    ("gramatica", re.compile(r"gramatica(?P<clave>.+)", re.IGNORECASE)),
    ("programa", re.compile(r"codigo(?P<clave>.+?)\d+", re.IGNORECASE)),
    ("programa", re.compile(r"p\d+(?P<clave>g\d+)", re.IGNORECASE)),
    ("gramatica", re.compile(r"(?P<clave>g\d+)", re.IGNORECASE)),
]


def clasificar(ruta):
    """(rol, clave) del archivo: ('programa', 'g1') para P1G1.txt,
    ('acciones', 'e') para accionesE.txt; None si no sigue la convención."""
    nombre, extension = os.path.splitext(os.path.basename(ruta))
    if extension.lower() != ".txt":
        return None
    for rol, patron in _PATRONES:
        coincidencia = patron.fullmatch(nombre)
        if coincidencia:
            return rol, coincidencia.group("clave").lower()
    return None


@dataclass
class ArchivosPrueba:
    carpeta: str
    clave: str
    gramatica: Optional[str] = None
    acciones: Optional[str] = None
    programas: List[str] = field(default_factory=list)

    @classmethod
    def desde_ruta(cls, ruta):
        """Busca en la carpeta de `ruta` los archivos con su misma clave.
        Devuelve None si `ruta` no sigue ninguna convención."""
        clasificacion = clasificar(ruta)
        if clasificacion is None:
            return None
        _, clave = clasificacion
        carpeta = os.path.dirname(os.path.abspath(ruta))

        archivos = cls(carpeta, clave)
        try:
            nombres = sorted(os.listdir(carpeta), key=_orden_natural)
        except OSError:
            nombres = [os.path.basename(ruta)]

        for nombre in nombres:
            otra = clasificar(nombre)
            if otra is None or otra[1] != clave:
                continue
            completa = os.path.join(carpeta, nombre)
            if otra[0] == "programa":
                archivos.programas.append(completa)
            elif getattr(archivos, otra[0]) is None:
                setattr(archivos, otra[0], completa)
        return archivos


def _orden_natural(nombre):
    """P2G1 antes que P10G1."""
    return [int(parte) if parte.isdigit() else parte.lower()
            for parte in re.split(r"(\d+)", nombre)]
