"""
La aritmética de Java donde Python haría otra cosa.

Es una reescritura Java → Java que usan los dos motores. Recorre el árbol
sintáctico, deduce los tipos (también de campos y métodos de otros archivos) y:

* ``a / b`` y ``a % b`` sin ningún decimal pasan a ``javaDiv`` / ``javaMod``
  (cociente truncado hacia cero y resto con el signo del dividendo);
* ``/=`` y ``%=`` hacen lo mismo, y un compuesto sobre un entero con un decimal
  vuelve a truncar;
* donde Java convierte un entero en ``double`` (declaración, asignación,
  argumento, ``return``, arreglo) el valor llega a Python como ``float``;
* ``(int) x`` y ``(double) x`` pasan a ``javaEntero`` / ``javaDecimal``.

Un tipo desconocido es ``""``; ``javaDiv`` y ``javaMod`` deciden al ejecutar.
"""

import os
import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Tuple

from anaLEX.motor.lexer import Lexer
from anaSINanaSEM.anaSinLR import AnaSinLR
from anaSINanaSEM.gramatica import Gramatica

_RUTA_GRAMATICA = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "anaSINanaSEM", "Gramatica Java", "GramaticaJava.txt")

# listas recursivas por la izquierda: se aplanan para no recorrer árboles muy hondos
_LISTAS = {"ListSentB", "ListMiem", "ListDecTipo", "ListImp", "ListExp",
           "ListInic", "ListDecl", "ListParam", "GpsSwitch", "ListCatch"}

_NORMALIZADOS = {
    "byte": "int", "short": "int", "int": "int", "long": "int",
    "Byte": "int", "Short": "int", "Integer": "int", "Long": "int",
    "float": "double", "double": "double", "Float": "double", "Double": "double",
    "char": "char", "Character": "char", "boolean": "boolean", "Boolean": "boolean",
}
_ENTEROS = ("int", "char")

# métodos de la biblioteca de Java, según de qué clase o por su nombre
_DE_CLASE = {
    ("Integer", "parseInt"): "int", ("Integer", "valueOf"): "int",
    ("Long", "parseLong"): "int", ("Long", "valueOf"): "int",
    ("Double", "parseDouble"): "double", ("Double", "valueOf"): "double",
    ("Float", "parseFloat"): "double", ("Float", "valueOf"): "double",
    ("Boolean", "parseBoolean"): "boolean", ("String", "valueOf"): "String",
    ("Math", "sqrt"): "double", ("Math", "pow"): "double",
    ("Math", "random"): "double", ("Math", "floor"): "double",
    ("Math", "ceil"): "double", ("Math", "round"): "int",
}
_DE_METODO = {
    "length": "int", "size": "int", "indexOf": "int", "lastIndexOf": "int",
    "compareTo": "int", "compareToIgnoreCase": "int", "hashCode": "int", "read": "int",
    "charAt": "char", "getMessage": "String", "toString": "String",
    "substring": "String", "toUpperCase": "String", "toLowerCase": "String",
    "trim": "String", "readLine": "String",
    "equals": "boolean", "equalsIgnoreCase": "boolean", "isEmpty": "boolean",
    "contains": "boolean", "startsWith": "boolean", "endsWith": "boolean",
    "nextInt": "int", "nextLong": "int", "nextShort": "int", "nextByte": "int",
    "siguienteEntero": "int", "nextDouble": "double", "nextFloat": "double",
    "siguienteDecimal": "double", "nextBoolean": "boolean", "siguienteBooleano": "boolean",
    "nextLine": "String", "next": "String", "siguienteLinea": "String", "siguiente": "String",
}
_CLASES_JAVA = {"Integer", "Long", "Double", "Float", "Boolean", "String", "Math"}
_ENTERO_DECIMAL = re.compile(r"^(0|[1-9][0-9_]*)[lL]?$")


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
            con_texto = [h for h in self.hijos if h.inicio is not None]
            self.inicio = con_texto[0].inicio if con_texto else None
            self.fin = con_texto[-1].fin if con_texto else None
        self.tipo = ""
        self.reemplazo = None                      # función que da el nuevo texto
        self.envolturas: List[Tuple[str, str]] = []

    def hijo(self, simbolo) -> Optional["Nodo"]:
        return next((h for h in self.hijos if h.simbolo == simbolo), None)

    def lexemas(self) -> List[str]:
        if self.token is not None:
            return [self.token.lexema]
        return [lexema for h in self.hijos for lexema in h.lexemas()]


class _Arbol(AnaSinLR):
    """El analizador LR del proyecto, apilando solo el árbol."""

    def _valor_desplazado(self, token):
        return Nodo(token.tipo, token=token)

    def _valor_reducido(self, numero, produccion, valores):
        simbolo = produccion.izquierda
        if simbolo in _LISTAS and valores and valores[0].simbolo == simbolo:
            lista = valores[0]
            lista.hijos += valores[1:]
            con_texto = [h for h in lista.hijos if h.inicio is not None]
            if con_texto:
                lista.inicio, lista.fin = con_texto[0].inicio, con_texto[-1].fin
            return lista
        return Nodo(simbolo, valores)


_analizador: Optional[_Arbol] = None


def arbol(fuente: str) -> Nodo:
    """Árbol sintáctico de ``fuente``; ``SyntaxError`` si no se puede analizar."""
    global _analizador
    tokens = Lexer().lexerFuente(fuente)
    if _analizador is None:
        gramatica = Gramatica()
        gramatica.cargar_desde_txt(_RUTA_GRAMATICA)
        _analizador = _Arbol(tokens, gramatica)        # construir la tabla es lo caro
    _analizador.tiraTokens = ["$" if t.tipo == "EOF" else t for t in tokens]
    if not _analizador.analizar(mostrar=False):
        raise SyntaxError("no se pudo analizar")
    return _analizador.pila_valores[-1]


@dataclass
class _Clase:
    base: str = ""
    campos: Dict[str, str] = field(default_factory=dict)
    metodos: Dict[str, Tuple[str, List[str]]] = field(default_factory=dict)
    constructor: List[str] = field(default_factory=list)


def _tipo_declarado(nodo: Nodo) -> str:
    """``int[]``, ``double`` o el nombre de la clase de un nodo de tipo."""
    texto = "".join(nodo.lexemas())
    base = texto.split("[")[0].split(".")[-1]
    return _NORMALIZADOS.get(base, base) + "[]" * texto.count("[")


def _nombre(nodo: Nodo) -> str:
    return nodo.lexemas()[-1]


def _declaradores(lista: Nodo) -> Iterable[Nodo]:
    return [h for h in lista.hijos if h.simbolo == "Decl"]


def _expresiones(args: Optional[Nodo]) -> List[Nodo]:
    if args is None or not args.hijos:
        return []
    return [h for h in args.hijos[0].hijos if h.simbolo == "Exp"]


def _tipos_parametros(opcional: Optional[Nodo]) -> List[str]:
    if opcional is None or not opcional.hijos:
        return []
    return [_tipo_declarado(p.hijos[0]) for p in opcional.hijos[0].hijos
            if p.simbolo == "Param"]


def _recorrer(nodo: Nodo, simbolo: str) -> Iterable[Nodo]:
    pendientes = [nodo]
    while pendientes:
        actual = pendientes.pop()
        if actual.simbolo == simbolo:
            yield actual
        else:
            pendientes.extend(reversed(actual.hijos))


class Aritmetica:
    def __init__(self, fuentes: Iterable[str]):
        """``fuentes``: todos los archivos del programa, para conocer sus clases."""
        self.clases: Dict[str, _Clase] = {}
        for fuente in fuentes:
            try:
                raiz = arbol(fuente)
            except SyntaxError:
                continue
            for declaracion in _recorrer(raiz, "DecTipo"):
                self._registrar_clase(declaracion)

    def _registrar_clase(self, nodo: Nodo) -> None:
        clase = self.clases[_nombre(nodo.hijo("Ident"))] = _Clase()
        herencia = nodo.hijo("Herencia")
        if herencia.hijos and herencia.hijos[0].simbolo == "extends":
            clase.base = _nombre(herencia.hijos[1])
        for miembro in _recorrer(nodo.hijo("CuerpoCl"), "Miembro"):
            if miembro.hijo("Bloque") is None:
                tipo = _tipo_declarado(miembro.hijo("Tipo"))
                for decl in _declaradores(miembro.hijo("ListDecl")):
                    clase.campos[_nombre(decl.hijos[0])] = tipo
                continue
            parametros = _tipos_parametros(miembro.hijo("ListParamOp"))
            segundo = miembro.hijos[1]
            if segundo.simbolo == "Ident":
                clase.constructor = parametros
            else:
                retorno = _tipo_declarado(segundo) if segundo.simbolo == "Tipo" else "void"
                clase.metodos[_nombre(miembro.hijo("Ident"))] = (retorno, parametros)

    def reescribir(self, fuente: str) -> str:
        raiz = arbol(fuente)
        self._ambitos: List[Dict[str, str]] = []
        self._clase = ""
        self._retorno = ""
        self._visitar(raiz)
        return fuente[:raiz.inicio] + self._texto(raiz, fuente) + fuente[raiz.fin:]

    def _texto(self, nodo: Nodo, fuente: str) -> str:
        if nodo.inicio is None:
            return ""
        if nodo.reemplazo is not None:
            texto = nodo.reemplazo(lambda n: self._texto(n, fuente))
        elif nodo.token is not None:
            texto = nodo.token.lexema
        else:
            partes, posicion = [], nodo.inicio
            for h in nodo.hijos:
                if h.inicio is None:
                    continue
                partes += [fuente[posicion:h.inicio], self._texto(h, fuente)]
                posicion = h.fin
            texto = "".join(partes) + fuente[posicion:nodo.fin]
        for antes, despues in nodo.envolturas:
            texto = antes + texto + despues
        return texto

    # ------------------------------------------------------------ consultas
    def _miembro(self, clase: str, nombre: str, atributo: str):
        vistas = set()
        while clase in self.clases and clase not in vistas:
            vistas.add(clase)
            hallado = getattr(self.clases[clase], atributo).get(nombre)
            if hallado is not None:
                return hallado
            clase = self.clases[clase].base
        return None

    def _variable(self, nombre: str) -> str:
        for ambito in reversed(self._ambitos):
            if nombre in ambito:
                return ambito[nombre]
        campo = self._miembro(self._clase, nombre, "campos")
        if campo is not None:
            return campo
        if nombre in self.clases or nombre in _CLASES_JAVA:
            return "clase:" + nombre
        return ""

    def _campo(self, base: str, nombre: str) -> str:
        if nombre == "length":
            return "int"
        if nombre in ("MAX_VALUE", "MIN_VALUE") and base in ("clase:Integer", "clase:Long"):
            return "int"
        return self._miembro(base.replace("clase:", ""), nombre, "campos") or ""

    def _llamada(self, base: str, metodo: str, argumentos: List[Nodo]) -> str:
        clase = base.replace("clase:", "")
        propio = self._miembro(clase, metodo, "metodos")
        if propio is not None:
            retorno, parametros = propio
            self._ampliar_todos(argumentos, parametros)
            return retorno
        if base.startswith("clase:"):
            if clase == "Math" and metodo in ("abs", "max", "min"):
                return self._comun([a.tipo for a in argumentos])
            if (clase, metodo) in _DE_CLASE:
                return _DE_CLASE[clase, metodo]
        return _DE_METODO.get(metodo, "")

    @staticmethod
    def _comun(tipos: List[str]) -> str:
        """El tipo del resultado de operar valores de ``tipos``."""
        if "double" in tipos:
            return "double"
        if tipos and all(t in _ENTEROS for t in tipos):
            return "int"
        return ""

    # ------------------------------------------------------------ conversión
    def _ampliar(self, nodo: Nodo, destino: str) -> None:
        """Donde Java guarda ``nodo`` en un ``double``, que llegue como float."""
        if destino != "double" or nodo.tipo in ("double", "null"):
            return
        interior = nodo
        while interior.token is None:
            con_texto = [h for h in interior.hijos if h.inicio is not None]
            if len(con_texto) == 2 and con_texto[0].simbolo == "-":
                interior = con_texto[1]
            elif len(con_texto) == 1:
                interior = con_texto[0]
            else:
                break
        literal = interior.token is not None and interior.simbolo in ("nint", "nlong") \
            and _ENTERO_DECIMAL.match(interior.token.lexema)
        if literal:                                 # 0 -> 0.0 se lee mejor
            interior.reemplazo = lambda _, n=literal.group(1): n + ".0"
        else:
            nodo.envolturas.append(("javaDecimal(", ")"))
        nodo.tipo = "double"

    def _ampliar_todos(self, nodos: List[Nodo], tipos: List[str]) -> None:
        for nodo, tipo in zip(nodos, tipos):
            self._ampliar(nodo, tipo)

    def _ampliar_inicial(self, inic: Nodo, tipo: str) -> None:
        hijo = inic.hijos[0]
        if hijo.simbolo == "Exp":
            self._ampliar(hijo, tipo)
            return
        lista = hijo.hijo("ListInic")
        if lista is not None and tipo.endswith("[]"):
            for elemento in lista.hijos:
                if elemento.simbolo == "Inic":
                    self._ampliar_inicial(elemento, tipo[:-2])

    # ------------------------------------------------------------ recorrido
    def _visitar(self, nodo: Nodo) -> str:
        if nodo.token is not None:
            return ""
        propio = getattr(self, "_v_" + nodo.simbolo, None)
        if propio is not None:
            nodo.tipo = propio(nodo) or ""
        else:
            tipos = [self._visitar(h) for h in nodo.hijos if h.token is None]
            if len(nodo.hijos) == 1 and tipos:
                nodo.tipo = tipos[0]
        return nodo.tipo

    def _hijos(self, nodo: Nodo) -> None:
        for h in nodo.hijos:
            self._visitar(h)

    def _en_ambito(self, nodo: Nodo, nuevo: Optional[Dict[str, str]] = None) -> None:
        self._ambitos.append(nuevo or {})
        self._hijos(nodo)
        self._ambitos.pop()

    def _v_DecTipo(self, nodo):
        anterior, self._clase = self._clase, _nombre(nodo.hijo("Ident"))
        self._hijos(nodo)
        self._clase = anterior

    def _v_Miembro(self, nodo):
        bloque = nodo.hijo("Bloque")
        if bloque is None:
            tipo = _tipo_declarado(nodo.hijo("Tipo"))
            for decl in _declaradores(nodo.hijo("ListDecl")):
                if len(decl.hijos) == 3:
                    self._visitar(decl.hijos[2])
                    self._ampliar_inicial(decl.hijos[2], tipo)
            return
        parametros = {}
        opcional = nodo.hijo("ListParamOp")
        if opcional.hijos:
            for p in opcional.hijos[0].hijos:
                if p.simbolo == "Param":
                    parametros[_nombre(p.hijos[1])] = _tipo_declarado(p.hijos[0])
        segundo = nodo.hijos[1]
        self._retorno = _tipo_declarado(segundo) if segundo.simbolo == "Tipo" else ""
        self._ambitos.append(parametros)
        self._visitar(bloque)
        self._ambitos.pop()

    def _v_Bloque(self, nodo):
        self._en_ambito(nodo)

    def _v_SentCer(self, nodo):
        if nodo.hijos[0].simbolo == "for":
            self._en_ambito(nodo)
        else:
            self._hijos(nodo)

    _v_SentAb = _v_SentCer

    def _v_SentTry(self, nodo):
        self._en_ambito(nodo)                       # los recursos son del bloque

    def _v_Catch(self, nodo):
        ident = nodo.hijo("Ident")
        self._ambitos.append({_nombre(ident): "Exception"})
        self._visitar(nodo.hijo("Bloque"))
        self._ambitos.pop()

    def _declarar(self, nombre: str, tipo: str) -> None:
        if self._ambitos:
            self._ambitos[-1][nombre] = tipo

    def _v_DeclVarL(self, nodo):
        declarado = _tipo_declarado(nodo.hijo("Tipo"))
        for decl in _declaradores(nodo.hijo("ListDecl")):
            tipo = declarado
            if len(decl.hijos) == 3:
                valor = self._visitar(decl.hijos[2])
                if tipo == "var":
                    tipo = valor
                self._ampliar_inicial(decl.hijos[2], tipo)
            self._declarar(_nombre(decl.hijos[0]), tipo)

    def _v_CabFor(self, nodo):
        if nodo.hijos[0].simbolo != "Tipo":
            self._hijos(nodo)
            return
        tipo = _tipo_declarado(nodo.hijos[0])
        coleccion = self._visitar(nodo.hijo("Exp"))
        if tipo == "var":
            tipo = coleccion[:-2] if coleccion.endswith("[]") else ""
        self._declarar(_nombre(nodo.hijo("Ident")), tipo)

    def _v_Rec(self, nodo):
        self._visitar(nodo.hijo("Exp"))
        self._declarar(_nombre(nodo.hijo("Ident")), _tipo_declarado(nodo.hijo("Tipo")))

    def _v_SentSim(self, nodo):
        self._hijos(nodo)
        if nodo.hijos[0].simbolo == "return" and nodo.hijo("Exp") is not None:
            self._ampliar(nodo.hijo("Exp"), self._retorno)
        return ""

    # ------------------------------------------------------------ expresiones
    def _v_Nombre(self, nodo):
        if len(nodo.hijos) == 1:
            return self._variable(_nombre(nodo))
        return self._campo(self._visitar(nodo.hijos[0]), _nombre(nodo.hijos[2]))

    def _v_Lit(self, nodo):
        return {"nint": "int", "nlong": "int", "nfloat": "double", "ndouble": "double",
                "caracter": "char", "cadena": "String", "true": "boolean",
                "false": "boolean", "null": "null"}.get(nodo.hijos[0].simbolo, "")

    def _v_Prim(self, nodo):
        primero = nodo.hijos[0]
        if primero.simbolo == "this":
            return self._clase
        if primero.simbolo == "(":
            return self._visitar(nodo.hijos[1])
        return self._visitar(primero)

    def _v_AccCampo(self, nodo):
        return self._campo(self._visitar(nodo.hijos[0]), _nombre(nodo.hijos[2]))

    def _v_AccArr(self, nodo):
        base = self._visitar(nodo.hijos[0])
        self._visitar(nodo.hijo("Exp"))
        return base[:-2] if base.endswith("[]") else ""

    def _v_LlamMet(self, nodo):
        primero = nodo.hijos[0]
        args = nodo.hijo("ArgsOp")
        if args is not None:
            self._visitar(args)
        argumentos = _expresiones(args)
        if primero.simbolo == "LlamSal":
            self._visitar(primero)
        elif primero.simbolo == "super":
            base = self.clases[self._clase].base if self._clase in self.clases else ""
            if nodo.hijos[1].simbolo == "(":
                if base in self.clases:
                    self._ampliar_todos(argumentos, self.clases[base].constructor)
            else:
                return self._llamada(base, _nombre(nodo.hijos[2]), argumentos)
        elif primero.simbolo == "String":
            return self._llamada("clase:String", _nombre(nodo.hijos[2]), argumentos)
        elif primero.simbolo == "Nombre" and nodo.hijos[1].simbolo == "(":
            if len(primero.hijos) == 1:
                return self._llamada(self._clase, _nombre(primero), argumentos)
            base = self._visitar(primero.hijos[0])
            return self._llamada(base, _nombre(primero.hijos[2]), argumentos)
        else:
            return self._llamada(
                self._visitar(primero), _nombre(nodo.hijos[2]), argumentos)
        return ""

    def _v_LlamSal(self, nodo):
        self._visitar(nodo.hijo("ArgsOp"))

    def _v_NuevoObj(self, nodo):
        args = nodo.hijo("ArgsOp")
        self._visitar(args)
        if nodo.hijos[1].simbolo != "Nombre":
            return nodo.hijos[1].token.lexema
        clase = _nombre(nodo.hijos[1])
        if clase in self.clases:
            self._ampliar_todos(_expresiones(args), self.clases[clase].constructor)
        return clase

    def _v_NuevoArr(self, nodo):
        self._hijos(nodo)
        tipo = _tipo_declarado(nodo.hijos[1])
        dimensiones = "".join(h.lexemas().count("[") * "[]" for h in nodo.hijos[2:]
                              if h.simbolo in ("ListDimExp", "Dims"))
        # los corchetes de dentro de un índice (new int[a[0]]) no son dimensiones
        lista = nodo.hijo("ListDimExp")
        if lista is not None:
            propias = 1
            while lista.hijos[0].simbolo == "ListDimExp":
                lista, propias = lista.hijos[0], propias + 1
            extra = nodo.hijo("Dims")
            dimensiones = "[]" * (propias + (extra.lexemas().count("[") if extra else 0))
        tipo += dimensiones
        inicial = nodo.hijo("InicArr")
        if inicial is not None:
            self._ampliar_inicial(Nodo("Inic", [inicial]), tipo)
        return tipo

    def _v_ExpUn(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        operador = nodo.hijos[0].simbolo
        tipo = self._visitar(nodo.hijos[1])
        if operador == "!":
            return "boolean"
        return "int" if tipo == "char" and operador in ("+", "-", "~") else tipo

    def _v_Conv(self, nodo):
        operando = nodo.hijos[-1]
        tipo = self._visitar(operando)
        if len(nodo.hijos) != 4:                     # (String) x, (int[]) x
            return _tipo_declarado(Nodo("Tipo", nodo.hijos[1:-2]))
        destino = _tipo_declarado(nodo.hijos[1])
        funcion = {"int": "javaEntero", "double": "javaDecimal"}.get(destino)
        if funcion and tipo != destino:
            interior = operando
            nodo.reemplazo = lambda texto: (
                f"{funcion}({texto(interior)})")
        return destino

    def _v_ExpPost(self, nodo):
        return self._visitar(nodo.hijos[0])

    def _v_ExpMult(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        izquierda, operador, derecha = nodo.hijos
        tipos = [self._visitar(izquierda), self._visitar(derecha)]
        resultado = self._comun(tipos)
        if operador.simbolo == "*" or (operador.simbolo == "/" and resultado == "double"):
            return resultado
        if operador.simbolo == "/":
            funcion = "javaDiv"
        else:
            funcion = "javaRestoDecimal" if resultado == "double" else "javaMod"
        nodo.reemplazo = lambda texto: (
            f"{funcion}({texto(izquierda).strip()}, {texto(derecha).strip()})")
        return resultado

    def _v_ExpAdit(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        tipos = [self._visitar(nodo.hijos[0]), self._visitar(nodo.hijos[2])]
        if nodo.hijos[1].simbolo == "+" and "String" in tipos:
            return "String"
        return self._comun(tipos)

    def _bits(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        tipos = [self._visitar(nodo.hijos[0]), self._visitar(nodo.hijos[2])]
        return "boolean" if "boolean" in tipos else self._comun(tipos)

    _v_ExpDesp = _v_ExpAndBit = _v_ExpXor = _v_ExpOrBit = _bits

    def _logica(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        self._hijos(nodo)
        return "boolean"

    _v_ExpRel = _v_ExpIgual = _v_ExpAndLog = _v_ExpOrLog = _logica

    def _v_ExpCond(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        self._visitar(nodo.hijos[0])
        si, no = nodo.hijos[2], nodo.hijos[4]
        tipos = [self._visitar(si), self._visitar(no)]
        if "double" in tipos:
            self._ampliar(si, "double")
            self._ampliar(no, "double")
            return "double"
        return tipos[0] if tipos[0] == tipos[1] else self._comun(tipos)

    def _v_Asig(self, nodo):
        izquierda, opera, derecha = nodo.hijos
        destino = self._visitar(izquierda)
        valor = self._visitar(derecha)
        operador = opera.hijos[0].token.lexema
        if operador == "=":
            self._ampliar(derecha, destino)
            return destino
        if operador not in ("+=", "-=", "*=", "/=", "%="):
            return destino
        trunca = destino in _ENTEROS and valor == "double"   # int x; x *= 1.5
        decimal = "double" in (destino, valor)
        simbolo = operador[0]
        if simbolo == "/" and not decimal:
            plantilla = "javaDiv({x}, {y})"
        elif simbolo == "%":
            plantilla = ("javaRestoDecimal" if decimal else "javaMod") + "({x}, {y})"
        elif trunca:
            plantilla = "{x} " + simbolo + " ({y})"
        else:
            return destino                                   # Python ya hace lo mismo
        if trunca:
            plantilla = "javaEntero(" + plantilla + ")"
        nodo.reemplazo = lambda texto: (
            texto(izquierda) + " = "
            + plantilla.format(x=texto(izquierda), y=texto(derecha)))
        return destino
