from pathlib import Path
import sys

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ_PROYECTO))

from src.Analizador_Sintactico.Primeros_Siguientes.primeros import Primeros
from src.Analizador_Sintactico.gramatica import Gramatica


def main():
    ruta_gramatica = Path(__file__).with_name('G1.txt')

    gramatica = Gramatica()
    gramatica.cargar_desde_txt(ruta_gramatica)

    primeros = Primeros(gramatica)
    tabla = primeros.calcular()

    for no_terminal in sorted(tabla):
        print(f"P({no_terminal}) = {{{', '.join(sorted(tabla[no_terminal]))}}}")


if __name__ == '__main__':
    main()