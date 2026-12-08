from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parents[2] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from dominio.fase2_sintactico.gramatica.gramatica import Gramatica
from dominio.fase2_sintactico.primeros_siguientes.primeros import Primeros
from dominio.fase2_sintactico.primeros_siguientes.siguientes import Siguientes
from dominio.fase2_sintactico.coleccion_canonica.coleccion import ColeccionCanonica
from dominio.fase2_sintactico.tabla_analisis.tabla_analisis import TablaAnalisis


def main():
    archivo = sys.argv[1] if len(sys.argv) > 1 else "G1.txt"
    ruta = Path(__file__).with_name(archivo)

    gramatica = Gramatica()
    gramatica.cargar_desde_txt(ruta)

    if not gramatica.es_aumentada():
        print("No es una gramatica aumentada")
        return

    primeros = Primeros(gramatica)
    primeros.calcular()
    siguientes = Siguientes(gramatica, primeros)
    siguientes.calcular()

    coleccion = ColeccionCanonica(gramatica).construir()
    TablaAnalisis(gramatica, coleccion, siguientes).construir().mostrar()


if __name__ == "__main__":
    main()
