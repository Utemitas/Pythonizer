"""
Qué puede cambiar mientras se ejecuta un trozo de código.

``range(0, n)`` calcula ``n`` una sola vez y Java lo vuelve a evaluar en cada
vuelta: solo son lo mismo si nada del cuerpo del ciclo lo modifica. El análisis
es por nombre y, ante la duda, supone que sí cambia.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Set

from dominio.fase4_traduccion.arbol.arbol import Nodo, asignacion, incremento, nombre

# no dependen de nada que pueda cambiar: las cadenas de Java son inmutables
_PUROS = {"length", "charAt", "indexOf", "lastIndexOf", "abs", "max", "min", "round",
          "compareTo", "equals", "isEmpty", "parseInt"}


@dataclass
class Efectos:
    escribe: Set[str] = field(default_factory=set)     # variables y campos
    lee: Set[str] = field(default_factory=set)
    llama: Set[str] = field(default_factory=set)
    elementos: bool = False                            # a[i] = …
    filas: bool = False                                # m[i] = otro arreglo
    lee_elementos: bool = False

    def unir(self, otro: "Efectos") -> None:
        self.escribe |= otro.escribe
        self.lee |= otro.lee
        self.llama |= otro.llama
        self.elementos |= otro.elementos
        self.filas |= otro.filas
        self.lee_elementos |= otro.lee_elementos


def de(nodo: Nodo) -> Efectos:
    """Los efectos directos de ``nodo`` (sin los de los métodos que llama)."""
    efectos = Efectos()
    for actual in nodo.recorrer():
        destino = incremento(actual) or asignacion(actual)
        if destino:
            objetivo = destino[0].desnudo()
            if objetivo.simbolo == "AccArr":
                efectos.elementos = True
                efectos.filas |= not objetivo.tipo or objetivo.tipo.endswith("[]")
            else:
                efectos.escribe.add(nombre(objetivo))
        elif actual.simbolo == "LlamMet":
            efectos.llama.add(metodo_llamado(actual))
        elif actual.simbolo == "NuevoObj":
            efectos.llama.add("new " + nombre(actual.hijos[1]))
        elif actual.simbolo == "AccArr":
            efectos.lee_elementos = True
        elif actual.simbolo == "Ident":
            efectos.lee.add(nombre(actual))
    return efectos


def metodo_llamado(llamada: Nodo) -> str:
    """El nombre del método de un nodo LlamMet."""
    if llamada.hijos[0].simbolo == "LlamSal":
        return "println"
    parentesis = next(i for i, h in enumerate(llamada.hijos) if h.simbolo == "(")
    anterior = llamada.hijos[parentesis - 1]
    return "super" if anterior.simbolo == "super" else nombre(anterior)


class EfectosDelPrograma:
    def __init__(self):
        self._metodos: Dict[str, Efectos] = {}

    def registrar(self, metodo: str, cuerpo: Nodo, locales: Set[str]) -> None:
        efectos = de(cuerpo)
        efectos.escribe -= locales
        efectos.lee -= locales
        self._metodos.setdefault(metodo, Efectos()).unir(efectos)

    def completos(self, nodo: Nodo) -> Efectos:
        """Los efectos de ``nodo`` y de todo lo que termina llamando."""
        return self._cerrar(de(nodo))

    def alcanzan(self, nodo: Nodo, variable: str) -> bool:
        """¿Algún método llamado desde ``nodo`` usa ``variable``?"""
        efectos = self._cerrar(Efectos(llama=de(nodo).llama))
        return variable in efectos.lee | efectos.escribe

    def _cerrar(self, efectos: Efectos) -> Efectos:
        pendientes: List[str] = list(efectos.llama)
        vistos: Set[str] = set()
        while pendientes:
            metodo = pendientes.pop()
            if metodo in vistos or metodo not in self._metodos:
                continue
            vistos.add(metodo)
            efectos.unir(self._metodos[metodo])
            pendientes += self._metodos[metodo].llama
        return efectos

    def es_estable(self, expresion: Nodo, cuerpo: Efectos) -> bool:
        """¿``expresion`` vale lo mismo antes y después de ejecutar ``cuerpo``?"""
        propios = self.completos(expresion)
        desconocidos = propios.llama - set(self._metodos) - _PUROS
        if propios.escribe or propios.elementos or desconocidos:
            return False
        if propios.lee & cuerpo.escribe:
            return False
        if not cuerpo.elementos:
            return True
        if any(m in self._metodos and self._cerrar(Efectos(llama={m})).lee_elementos
               for m in propios.llama):
            return False
        # m[i].length solo cambia si se reemplaza la fila; a[0], con cualquier escritura
        return not any(
            cuerpo.filas or not actual.tipo.endswith("[]")
            for actual in expresion.recorrer() if actual.simbolo == "AccArr")
