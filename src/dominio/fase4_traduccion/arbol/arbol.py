"""
Árbol sintáctico de una fuente Java, construido con el analizador LR propio.

Las pasadas de esta fase no imprimen el árbol: le ponen a algunos nodos un
``reemplazo`` (una función que da su nuevo texto) y ``texto`` reconstruye la
fuente con esos cambios.
"""

from typing import Iterable, List, Optional, Tuple

from dominio.fase1_lexico.afd.lexer import Lexer
from dominio.fase2_sintactico.analizador_lr.ana_sin_lr import AnaSinLR
from dominio.fase2_sintactico.gramatica.gramatica import Gramatica
from rutas import GRAMATICA_JAVA

# listas recursivas por la izquierda: se aplanan para no recorrer árboles muy hondos
_LISTAS = {"ListSentB", "ListMiem", "ListDecTipo", "ListImp", "ListExp",
           "ListInic", "ListDecl", "ListParam", "GpsSwitch", "ListCatch"}


class Nodo:
    __slots__ = ("simbolo", "hijos", "token", "inicio", "fin", "tipo",
                 "reemplazo", "envolturas")

    def __init__(self, simbolo, hijos=(), token=None):
        self.simbolo = simbolo
        self.hijos = list(hijos)
        self.token = token
        if token is not None:
            self.inicio = token.posicion
            self.fin = token.posicion + len(token.lexema)
        else:
            self.medir()
        self.tipo = ""
        self.reemplazo = None                      # función que da el nuevo texto
        self.envolturas: List[Tuple[str, str]] = []

    def medir(self) -> None:
        con_texto = self.con_texto()
        self.inicio = con_texto[0].inicio if con_texto else None
        self.fin = con_texto[-1].fin if con_texto else None

    def con_texto(self) -> List["Nodo"]:
        return [h for h in self.hijos if h.inicio is not None]

    def hijo(self, simbolo) -> Optional["Nodo"]:
        return next((h for h in self.hijos if h.simbolo == simbolo), None)

    def lexemas(self) -> List[str]:
        if self.token is not None:
            return [self.token.lexema]
        return [lexema for h in self.hijos for lexema in h.lexemas()]

    def recorrer(self, sin_entrar_en=lambda nodo: False) -> Iterable["Nodo"]:
        """El nodo y sus descendientes, en orden."""
        pendientes = [self]
        while pendientes:
            actual = pendientes.pop()
            yield actual
            if actual is self or not sin_entrar_en(actual):
                pendientes.extend(reversed(actual.hijos))

    def desnudo(self) -> "Nodo":
        """El nodo que de verdad contiene algo, bajo las reglas unitarias."""
        nodo = self
        while nodo.token is None and len(nodo.con_texto()) == 1:
            nodo = nodo.con_texto()[0]
        return nodo


class _Arbol(AnaSinLR):
    """El analizador LR del proyecto, apilando solo el árbol."""

    def _registrar(self, entrada, puntero, accion):
        pass                                       # aquí no hace falta la traza

    def _valor_desplazado(self, token):
        return Nodo(token.tipo, token=token)

    def _valor_reducido(self, numero, produccion, valores):
        simbolo = produccion.izquierda
        if simbolo in _LISTAS and valores and valores[0].simbolo == simbolo:
            lista = valores[0]
            lista.hijos += valores[1:]
            lista.medir()
            return lista
        return Nodo(simbolo, valores)


_analizador: Optional[_Arbol] = None


def arbol(fuente: str) -> Nodo:
    """Árbol sintáctico de ``fuente``; ``SyntaxError`` si no se puede analizar."""
    global _analizador
    tokens = Lexer().lexerFuente(fuente)
    if _analizador is None:
        gramatica = Gramatica()
        gramatica.cargar_desde_txt(GRAMATICA_JAVA)
        _analizador = _Arbol(tokens, gramatica)        # construir la tabla es lo caro
    _analizador.tiraTokens = ["$" if t.tipo == "EOF" else t for t in tokens]
    if not _analizador.analizar(mostrar=False):
        raise SyntaxError("no se pudo analizar")
    return _analizador.pila_valores[-1]


def texto(nodo: Nodo, fuente: str) -> str:
    """El texto de ``nodo`` con los reemplazos aplicados."""
    if nodo.inicio is None:
        return ""
    if nodo.reemplazo is not None:
        resultado = nodo.reemplazo(lambda n: texto(n, fuente))
    elif nodo.token is not None:
        resultado = nodo.token.lexema
    else:
        partes, posicion = [], nodo.inicio
        for h in nodo.con_texto():
            partes += [fuente[posicion:h.inicio], texto(h, fuente)]
            posicion = h.fin
        resultado = "".join(partes) + fuente[posicion:nodo.fin]
    for antes, despues in nodo.envolturas:
        resultado = antes + resultado + despues
    return resultado


# ------------------------------------------------------------ consultas comunes
def nombre(nodo: Nodo) -> str:
    return nodo.lexemas()[-1]


def nombre_simple(nodo: Nodo) -> Optional[str]:
    """``x`` si el nodo es solo ese nombre; None si es otra cosa."""
    hoja = nodo.desnudo()
    return hoja.token.lexema if hoja.simbolo in ("id", "args", "in", "out") else None


def sin_parentesis(nodo: Nodo) -> Nodo:
    nodo = nodo.desnudo()
    while nodo.simbolo == "Prim" and nodo.hijos[0].simbolo == "(":
        nodo = nodo.hijos[1].desnudo()
    return nodo


def declaradores(lista: Nodo) -> List[Nodo]:
    return [h for h in lista.hijos if h.simbolo == "Decl"]


def expresiones(args: Optional[Nodo]) -> List[Nodo]:
    if args is None or not args.hijos:
        return []
    return [h for h in args.hijos[0].hijos if h.simbolo == "Exp"]


def incremento(nodo: Nodo) -> Optional[Tuple[Nodo, str, bool]]:
    """(operando, "+" o "-", es prefijo) si el nodo es ``x++``, ``--x``…"""
    if len(nodo.hijos) == 2:
        primero, segundo = nodo.hijos
        if nodo.simbolo == "ExpPost" and segundo.simbolo in ("++", "--"):
            return primero, segundo.simbolo[0], False
        if nodo.simbolo == "ExpUn" and primero.simbolo in ("++", "--"):
            return segundo, primero.simbolo[0], True
    return None


def asignacion(nodo: Nodo) -> Optional[Tuple[Nodo, str, Nodo]]:
    """(destino, operador, valor) si el nodo es una asignación."""
    if nodo.simbolo != "Asig":
        return None
    izquierda, opera, derecha = nodo.hijos
    return izquierda, opera.hijos[0].token.lexema, derecha


BUCLES = ("for", "while", "do")


def es_bucle(nodo: Nodo) -> bool:
    return nodo.simbolo in ("SentCer", "SentAb") and nodo.hijos[0].simbolo in BUCLES
