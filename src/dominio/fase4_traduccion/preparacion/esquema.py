"""
Esquema de un archivo Java: paquete, importaciones, clases y sus miembros.

Trabaja sobre los tokens del analizador léxico propio y solo mira la
estructura (llaves, paréntesis y ``;``); la comprobación de la sintaxis la
sigue haciendo el analizador que traduce cada archivo.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from dominio.fase1_lexico.afd.lexer import Lexer

PRIMITIVOS = {"byte", "short", "int", "long", "char", "float", "double", "boolean"}
TIPOS_RESERVADOS = PRIMITIVOS | {"String", "Scanner", "var"}
MODIFICADORES = {
    "public", "private", "protected", "static", "final", "abstract",
    "synchronized", "transient", "volatile", "native",
}
_NOMBRES = {"id", "args", "in", "out"}
_PARES = {"(": ")", "[": "]", "{": "}"}


def es_nombre(token) -> bool:
    return token is not None and token.tipo in _NOMBRES


@dataclass
class Importacion:
    nombre: str          # "modelo.Persona" o "modelo" si termina en .*
    estatica: bool
    comodin: bool
    linea: int
    columna: int


@dataclass
class Campo:
    nombre: str
    estatico: bool
    tipo: str = ""       # "" para arreglos
    inicial: Optional[Tuple[int, int]] = None    # rango de tokens del valor inicial


@dataclass
class Metodo:
    nombre: str
    estatico: bool
    constructor: bool
    parentesis: int      # índice del "(" de los parámetros
    llave: int           # índice del "{" del cuerpo
    fin: int             # índice del "}" que lo cierra


@dataclass
class Clase:
    nombre: str
    base: Optional[str] = None
    campos: Dict[str, Campo] = field(default_factory=dict)
    metodos: List[Metodo] = field(default_factory=list)


class Archivo:
    def __init__(self, ruta: str, fuente: str):
        self.ruta = ruta
        self.fuente = fuente
        self.tokens = [t for t in Lexer().lexerFuente(fuente) if t.tipo != "EOF"]
        self.pareja = self._emparejar()
        self.paquete = ""
        self.importaciones: List[Importacion] = []
        self.clases: List[Clase] = []
        self._leer()

    def tipo(self, i: int) -> str:
        return self.tokens[i].tipo if 0 <= i < len(self.tokens) else ""

    def token(self, i: int):
        return self.tokens[i] if 0 <= i < len(self.tokens) else None

    def cierre(self, i: int, tope: int = None) -> int:
        """Índice del símbolo que cierra el abierto en ``i``."""
        return self.pareja.get(i, len(self.tokens) if tope is None else tope)

    def _emparejar(self) -> Dict[int, int]:
        pilas = {cierre: [] for cierre in _PARES.values()}
        parejas = {}
        for i, t in enumerate(self.tokens):
            if t.tipo in _PARES:
                pilas[_PARES[t.tipo]].append(i)
            elif t.tipo in pilas and pilas[t.tipo]:
                parejas[pilas[t.tipo].pop()] = i
        return parejas

    # ------------------------------------------------------------ lectura
    def _leer(self) -> None:
        i, total = 0, len(self.tokens)
        while i < total:
            tipo = self.tipo(i)
            if tipo in ("package", "import"):
                fin = i + 1
                while fin < total and self.tipo(fin) != ";":
                    fin += 1
                partes = self.tokens[i + 1:fin]
                if tipo == "package":
                    self.paquete = "".join(t.lexema for t in partes)
                else:
                    estatica = bool(partes) and partes[0].tipo == "static"
                    nombre = "".join(t.lexema for t in partes[1 if estatica else 0:])
                    comodin = nombre.endswith(".*")
                    self.importaciones.append(Importacion(
                        nombre[:-2] if comodin else nombre, estatica, comodin,
                        self.tokens[i].linea, self.tokens[i].columna))
                i = fin + 1
                continue
            if tipo == "class" and es_nombre(self.token(i + 1)):
                clase = Clase(self.tokens[i + 1].lexema)
                k = i + 2
                while k < total and self.tipo(k) != "{":
                    if self.tipo(k) == "extends" and es_nombre(self.token(k + 1)):
                        partes = [self.tokens[k + 1].lexema]
                        while self.tipo(k + 2) == "." and es_nombre(self.token(k + 3)):
                            partes.append(self.tokens[k + 3].lexema)
                            k += 2
                        clase.base = partes[-1]
                    k += 1
                self.clases.append(clase)
                if k < total:
                    fin = self.cierre(k)
                    self._leer_miembros(clase, k, fin)
                    i = fin + 1
                    continue
            elif tipo == "{":
                i = self.cierre(i) + 1
                continue
            i += 1

    def _leer_miembros(self, clase: Clase, llave: int, fin: int) -> None:
        j = llave + 1
        while j < fin:
            inicio, parentesis, asigna = j, None, False
            while j < fin:
                tipo = self.tipo(j)
                if tipo == "(" and not asigna and parentesis is None:
                    parentesis = j
                if tipo in ("(", "["):
                    j = self.cierre(j, fin) + 1
                    continue
                if tipo == "=":
                    asigna = True
                if tipo == ";":
                    break
                if tipo == "{":
                    if not asigna:
                        break
                    j = self.cierre(j, fin) + 1
                    continue
                j += 1
            if j >= fin:
                return
            if self.tipo(j) == "{":
                cierre = self.cierre(j, fin)
                if parentesis is not None and es_nombre(self.token(parentesis - 1)):
                    previos = [t.tipo for t in self.tokens[inicio:parentesis - 1]]
                    nombre = self.tokens[parentesis - 1].lexema
                    clase.metodos.append(Metodo(
                        nombre, "static" in previos,
                        nombre == clase.nombre and all(p in MODIFICADORES for p in previos),
                        parentesis, j, cierre))
                j = cierre + 1
            else:
                if parentesis is None or asigna:
                    self._leer_campo(clase, inicio, j)
                j += 1

    def _leer_campo(self, clase: Clase, k: int, fin: int) -> None:
        estatico = False
        while k < fin and (self.tipo(k) in MODIFICADORES or self.tipo(k) == "@"):
            if self.tipo(k) == "@":
                k += 2
                if self.tipo(k) == "(":
                    k = self.cierre(k, fin) + 1
                continue
            estatico = estatico or self.tipo(k) == "static"
            k += 1
        tipo = self.tipo(k)
        k += 1
        while self.tipo(k) == "." and k < fin:
            k += 2
        while self.tipo(k) == "[" and k < fin:
            tipo = ""
            k = self.cierre(k, fin) + 1
        while k < fin and es_nombre(self.token(k)):
            campo = Campo(self.tokens[k].lexema, estatico,
                          "" if self.tipo(k + 1) == "[" else tipo)
            clase.campos[campo.nombre] = campo
            k += 1
            while self.tipo(k) == "[":
                k = self.cierre(k, fin) + 1
            if self.tipo(k) == "=":
                valor = k + 1
                while k < fin and self.tipo(k) != ",":
                    k = self.cierre(k, fin) + 1 if self.tipo(k) in _PARES else k + 1
                campo.inicial = (valor, k)
            if self.tipo(k) != ",":
                return
            k += 1
