"""
Traduce el proyecto de ejemplo con los dos backends, ejecuta el Python generado
y compara la salida con la que daría Java.

    python tests/Proyecto_Paquetes/probar.py
"""

import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "src"))

from aplicacion.fase4_traduccion.proyecto import Proyecto, escribir
from aplicacion.fase4_traduccion.traductores import TraductorBison, TraductorLR, nombre_bison, nombre_lr

ESPERADO = """\
* Ana (20)
* Luis (23) estudia ISC
Personas creadas: 2
Lineas guardadas: 2
> Ana,20
> Luis,23
Recuperado: * Luis (23) estudia ISC
Ana
Luis
"""


def leer(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return archivo.read()


def probar(nombre, traductor, normalizar):
    entrada = os.path.join(AQUI, "Main.java")
    proyecto = Proyecto(entrada, leer, normalizar)
    revision = traductor(proyecto.fuente_revision(entrada), proyecto.tipos)
    salida = proyecto.generar(traductor) if revision.aceptada else None
    if salida is None:
        print(f"{nombre}: FALLA al traducir", revision.errores, *proyecto.errores, sep="\n")
        return False
    with tempfile.TemporaryDirectory() as carpeta:
        principal = escribir(salida, os.path.join(carpeta, "py"))
        proceso = subprocess.run(
            [sys.executable, principal], cwd=carpeta,
            capture_output=True, text=True, timeout=30)
    correcto = proceso.returncode == 0 and proceso.stdout == ESPERADO
    print(f"{nombre}: {'OK' if correcto else 'FALLA'}")
    if not correcto:
        print(proceso.stdout, proceso.stderr, sep="\n")
    return correcto


if __name__ == "__main__":
    resultados = [
        probar("LR", TraductorLR(), nombre_lr),
        probar("Bison", TraductorBison(), nombre_bison),
    ]
    sys.exit(0 if all(resultados) else 1)
