from pathlib import Path
import sys


SRC_DIR = Path(__file__).resolve().parents[2]
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from anaSIN.gramatica import Gramatica
from anaSIN.Coleccion_Canonica.elementocanonica import ElementoCanonica
from anaSIN.Coleccion_Canonica.estadocanonica import EstadoCanonica
from anaSIN.Coleccion_Canonica.coleccioncanonica import ColeccionCanonica

import sys


def formatear_conjunto(elementos):
    return "{" + "".join(str(elemento) for elemento in elementos) + "}"


def main():

    gramatica = Gramatica()
    gramatica.cargar_desde_txt(Path(__file__).with_name("G1.txt"))  
    if gramatica.es_aumentada():
        coleccion = ColeccionCanonica(gramatica).construir()
        
        elemento_inicial = ElementoCanonica(gramatica.producciones[0])
        print(
            f"cerradura({formatear_conjunto([elemento_inicial])}) "
            f"I0 = {formatear_conjunto(coleccion.estados[0].elementos)}"
        )
        print()

        for (origen, simbolo), destino in coleccion.transiciones.items():
            print(
                f"cerradura(Ir_a(I{origen}, {simbolo})) = "
                f"{formatear_conjunto(coleccion.estados[destino].elementos)} = I{destino}"
            )

        for indice in coleccion.estados_aceptacion:
            print(f"Ir_a(I{indice}, $) = aceptación")
    else:
        print("No es una gramatica aumentada")

if __name__ == "__main__":
    main()