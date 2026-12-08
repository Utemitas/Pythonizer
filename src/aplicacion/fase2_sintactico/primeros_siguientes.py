"""Conjuntos PRIMEROS y SIGUIENTES."""

from typing import List, Tuple

from aplicacion.fase2_sintactico import gramaticas
from dominio.fase2_sintactico.primeros_siguientes.primeros import Primeros
from dominio.fase2_sintactico.primeros_siguientes.siguientes import Siguientes


def ejecutar(texto_gramatica: str) -> Tuple[dict, dict, List[str]]:
    """(primeros, siguientes, orden en que se muestran los no terminales)."""
    gramatica = gramaticas.cargar(texto_gramatica)
    primeros = Primeros(gramatica)
    resultado = primeros.calcular()
    siguientes = Siguientes(gramatica, primeros).calcular()
    # como aparecen en el archivo; al final, los que no tienen producciones
    orden = list(dict.fromkeys(p.izquierda for p in gramatica.producciones))
    orden += sorted(gramatica.no_terminales - set(orden))
    return resultado, siguientes, orden
