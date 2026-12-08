"""
Traduce los ejemplos de tests/transpilador con los dos motores, ejecuta el Python
y compara su salida con la del programa Java original (necesita javac y java).

    python tests/probar_transpilador.py [nombre ...]
"""

import os
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
EJEMPLOS = os.path.join(AQUI, "transpilador")
sys.path.insert(0, os.path.join(AQUI, "..", "src"))

from aplicacion.fase4_traduccion.proyecto import Proyecto, escribir
from aplicacion.fase4_traduccion.traductores import TraductorBison, TraductorLR, nombre_bison, nombre_lr

# el único texto que cambia a propósito: es el mensaje de la excepción de Python
MENSAJES = {"/ by zero": "division by zero"}

ENTRADA = "7\nhola mundo\n5\n"          # lo que se teclea en los ejemplos con Scanner

MOTORES = (("LR", TraductorLR, nombre_lr), ("Bison", TraductorBison, nombre_bison))


def leer(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return archivo.read()


def entradas():
    """(nombre, ruta del archivo con main) de cada ejemplo suelto o proyecto."""
    for nombre in sorted(os.listdir(EJEMPLOS)):
        ruta = os.path.join(EJEMPLOS, nombre)
        if nombre.endswith(".java"):
            yield nombre[:-5], ruta
        elif os.path.isfile(os.path.join(ruta, "Main.java")):
            yield nombre, os.path.join(ruta, "Main.java")


def ejecutar(comando, carpeta):
    return subprocess.run(comando, cwd=carpeta, input=ENTRADA,
                          capture_output=True, text=True, timeout=60)


def salida_java(entrada, carpeta):
    clases = os.path.join(carpeta, "clases")
    compilar = ejecutar(
        ["javac", "-d", clases, "-sourcepath", os.path.dirname(entrada), entrada], carpeta)
    if compilar.returncode:
        raise RuntimeError(compilar.stderr)
    clase = os.path.splitext(os.path.basename(entrada))[0]
    proceso = ejecutar(["java", "-cp", clases, clase], carpeta)
    if proceso.returncode:
        raise RuntimeError(proceso.stderr)
    salida = proceso.stdout
    for java, python in MENSAJES.items():
        salida = salida.replace(java, python)
    return salida


def traducir(entrada, traductor, normalizar):
    proyecto = Proyecto(entrada, leer, normalizar)
    revision = traductor(proyecto.fuente_revision(entrada), proyecto.tipos)
    if not revision.aceptada:
        raise RuntimeError(f"revisión rechazada: {revision.errores}")
    salida = proyecto.generar(traductor)
    if salida is None:
        raise RuntimeError("\n".join(str(e) for e in proyecto.errores))
    return salida


def probar(nombre, entrada):
    with tempfile.TemporaryDirectory() as carpeta:
        try:
            esperado = salida_java(entrada, carpeta)
        except RuntimeError as error:
            print(f"{nombre}: el Java no corre\n{error}")
            return False
        correcto = True
        for motor, clase, normalizar in MOTORES:
            try:
                salida = traducir(entrada, clase(), normalizar)
                principal = escribir(salida, os.path.join(carpeta, motor))
                proceso = ejecutar([sys.executable, principal], carpeta)
                if proceso.returncode or proceso.stdout != esperado:
                    raise RuntimeError(
                        f"--- Java:\n{esperado}--- Python:\n{proceso.stdout}{proceso.stderr}")
                print(f"{nombre} [{motor}]: OK")
            except Exception as error:
                print(f"{nombre} [{motor}]: FALLA\n{error}")
                correcto = False
        return correcto


if __name__ == "__main__":
    pedidos = sys.argv[1:]
    resultados = [probar(n, e) for n, e in entradas() if not pedidos or n in pedidos]
    sys.exit(0 if all(resultados) else 1)
