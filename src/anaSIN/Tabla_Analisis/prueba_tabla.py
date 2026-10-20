from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from anaSIN.gramatica import Gramatica
from anaSIN.primeros_siguientes.primeros import Primeros
from anaSIN.primeros_siguientes.siguientes import Siguientes
from anaSIN.Coleccion_Canonica.coleccioncanonica import ColeccionCanonica
from anaSIN.Tabla_Analisis.tabla_analisis import TablaAnalisis


def main():
    archivo = sys.argv[1] if len(sys.argv) > 1 else "G1.txt"
    ruta = Path(__file__).resolve().parents[1] / "Coleccion_Canonica" / archivo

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
