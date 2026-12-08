"""
Tipos de Java y las operaciones que dependen de ellos.

Es una reescritura Java → Java que usan los dos motores. Recorre el árbol
sintáctico, deduce los tipos (también de campos y métodos de otros archivos) y
marca como ``nativo…`` lo que Python escribe de otra forma:

* ``a / b`` entre enteros descarta los decimales (hacia cero) y ``a % b`` lleva el
  signo del dividendo; si se sabe que no hay negativos, son ``//`` y ``%``;
* donde Java convierte un valor (entero a ``double``, ``char`` a entero, cualquier
  cosa a texto al concatenar) la conversión se hace explícita;
* los métodos de ``String``, ``Math``, ``Integer``… y las clases de ``java.io``.

``generacion/nativo.py`` cambia después cada marca por su código. Un tipo
desconocido es ``""``.
"""

import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from dominio.fase4_traduccion.arbol.arbol import (
    Nodo, arbol, asignacion, declaradores, expresiones, incremento, nombre,
    nombre_simple, sin_parentesis, texto,
)
from dominio.fase4_traduccion.control import bucles, seleccion
from dominio.fase4_traduccion.control.efectos import EfectosDelPrograma
from dominio.fase4_traduccion.generacion import nativo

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
    ("Math", "ceil"): "double", ("Math", "round"): "int", ("String", "format"): "String",
}
_DE_METODO = {
    "length": "int", "size": "int", "indexOf": "int", "lastIndexOf": "int",
    "compareTo": "int", "compareToIgnoreCase": "int", "hashCode": "int", "read": "int",
    "charAt": "char", "getMessage": "String", "toString": "String",
    "substring": "String", "toUpperCase": "String", "toLowerCase": "String",
    "trim": "String", "readLine": "String", "replace": "String", "concat": "String",
    "split": "String[]", "toCharArray": "char[]",
    "getName": "String", "getPath": "String", "getAbsolutePath": "String",
    "listFiles": "File[]", "exists": "boolean", "isFile": "boolean",
    "isDirectory": "boolean", "createNewFile": "boolean", "mkdir": "boolean",
    "mkdirs": "boolean", "delete": "boolean", "hasNext": "boolean",
    "hasNextLine": "boolean", "hasNextInt": "boolean", "hasNextDouble": "boolean",
    "readInt": "int", "readLong": "int", "readDouble": "double",
    "readBoolean": "boolean", "readUTF": "String",
    "equals": "boolean", "equalsIgnoreCase": "boolean", "isEmpty": "boolean",
    "contains": "boolean", "startsWith": "boolean", "endsWith": "boolean",
    "nextInt": "int", "nextLong": "int", "nextShort": "int", "nextByte": "int",
    "siguienteEntero": "int", "nextDouble": "double", "nextFloat": "double",
    "siguienteDecimal": "double", "nextBoolean": "boolean", "siguienteBooleano": "boolean",
    "nextLine": "String", "next": "String", "siguienteLinea": "String", "siguiente": "String",
}
_CLASES_JAVA = {"Integer", "Long", "Double", "Float", "Boolean", "String", "Math"}
_ENTERO_DECIMAL = re.compile(r"^(0|[1-9][0-9_]*)[lL]?$")

_ESCRITORES = ("FileWriter", "BufferedWriter", "PrintWriter")
_LECTORES = ("FileReader", "BufferedReader")
_FAMILIA = {
    "String": "String", "File": "File",
    "Scanner": "Teclado",                   # el de archivo es LectorArchivo
    **dict.fromkeys(_ESCRITORES, "Escritor"), **dict.fromkeys(_LECTORES, "Lector"),
}
_ABRIR = {
    "FileReader": "Lectura", "FileWriter": "Escritura",
    "FileInputStream": "LecturaBinaria", "FileOutputStream": "EscrituraBinaria",
}
# solo envuelven a otro flujo: en Python es el mismo archivo
_ENVOLTORIOS = ("BufferedReader", "BufferedWriter", "PrintWriter",
                "ObjectInputStream", "ObjectOutputStream")
_CONSTANTES = {
    ("Integer", "MAX_VALUE"): ("MAX", "int"), ("Integer", "MIN_VALUE"): ("MIN", "int"),
    ("Long", "MAX_VALUE"): ("MAX", "int"), ("Long", "MIN_VALUE"): ("MIN", "int"),
    ("Math", "PI"): ("PI", "double"), ("Math", "E"): ("E", "double"),
}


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


def _tipos_parametros(opcional: Optional[Nodo]) -> List[str]:
    if opcional is None or not opcional.hijos:
        return []
    return [_tipo_declarado(p.hijos[0]) for p in opcional.hijos[0].hijos
            if p.simbolo == "Param"]


def _recorrer(nodo: Nodo, simbolo: str) -> Iterable[Nodo]:
    return (n for n in nodo.recorrer(sin_entrar_en=lambda n: n.simbolo == simbolo)
            if n.simbolo == simbolo)


def _locales(metodo: Nodo) -> Set[str]:
    """Parámetros y variables declaradas en el método."""
    nombres = set()
    for nodo in metodo.recorrer():
        if nodo.simbolo in ("Param", "Decl", "Rec", "Catch", "CabFor"):
            ident = nodo.hijo("Ident")
            if ident is not None:
                nombres.add(nombre(ident))
    return nombres


def _declarados_largos(raiz: Nodo, sin_entrar_en=lambda nodo: False) -> Set[str]:
    """Los nombres declarados ``long``."""
    nombres = set()
    for nodo in raiz.recorrer(sin_entrar_en):
        tipo = nodo.hijo("Tipo")
        if tipo is None or tipo.lexemas()[0] not in ("long", "Long"):
            continue
        lista = nodo.hijo("ListDecl")
        hallados = declaradores(lista) if lista else [nodo.hijo("Ident")]
        nombres |= {d.lexemas()[0] for d in hallados if d is not None}
    return nombres


def _es_puro(nodo: Nodo) -> bool:
    """Se puede escribir dos veces sin que cambie nada."""
    return not any(n.simbolo in ("LlamMet", "NuevoObj", "NuevoArr", "Asig") or incremento(n)
                   for n in nodo.recorrer())


class Tipos:
    def __init__(self, fuentes: Iterable[str], familia_escaner: str = "EscanerMixto"):
        """``fuentes``: todos los archivos del programa, para conocer sus clases.
        ``familia_escaner``: cómo se guardan los Scanner de archivo."""
        self.clases: Dict[str, _Clase] = {}
        self.efectos = EfectosDelPrograma()
        self.familias = {**_FAMILIA, "LectorArchivo": familia_escaner}
        self.avisos: List[str] = []
        self._largos: Set[str] = set()          # campos y métodos de tipo long
        self._largos_locales: Set[str] = set()
        for fuente in fuentes:
            try:
                raiz = arbol(fuente)
            except SyntaxError:
                continue
            for declaracion in _recorrer(raiz, "DecTipo"):
                self._registrar_clase(declaracion)
            self._largos |= _declarados_largos(
                raiz, sin_entrar_en=lambda n: n.simbolo in ("Bloque", "ListParamOp"))

    def _registrar_clase(self, nodo: Nodo) -> None:
        clase = self.clases[nombre(nodo.hijo("Ident"))] = _Clase()
        herencia = nodo.hijo("Herencia")
        if herencia.hijos and herencia.hijos[0].simbolo == "extends":
            clase.base = nombre(herencia.hijos[1])
        for miembro in _recorrer(nodo.hijo("CuerpoCl"), "Miembro"):
            if miembro.hijo("Bloque") is None:
                tipo = _tipo_declarado(miembro.hijo("Tipo"))
                for decl in declaradores(miembro.hijo("ListDecl")):
                    clase.campos[nombre(decl.hijos[0])] = tipo
                continue
            parametros = _tipos_parametros(miembro.hijo("ListParamOp"))
            segundo = miembro.hijos[1]
            locales = _locales(miembro)
            if segundo.simbolo == "Ident":
                clase.constructor = parametros
                for llamada in ("new " + nombre(segundo), "super"):
                    self.efectos.registrar(llamada, miembro.hijo("Bloque"), locales)
            else:
                self.efectos.registrar(
                    nombre(miembro.hijo("Ident")), miembro.hijo("Bloque"), locales)
                retorno = _tipo_declarado(segundo) if segundo.simbolo == "Tipo" else "void"
                clase.metodos[nombre(miembro.hijo("Ident"))] = (retorno, parametros)

    def reescribir(self, fuente: str) -> str:
        raiz = arbol(fuente)
        self._ambitos: List[Dict[str, str]] = []
        self._clase = ""
        self._retorno = ""
        self._asignadas: Dict[str, List[Optional[Nodo]]] = {}
        self._sueltos: Set[int] = set()         # x++ que ya es una sentencia
        self._contra_cero: Set[int] = set()     # a % b que solo se compara con 0
        self._visitar(raiz)
        for miembro in _recorrer(raiz, "Miembro"):
            if miembro.hijo("Bloque") is not None:
                bucles.reescribir(miembro, self.efectos)
                seleccion.reescribir(miembro, self.avisos)
        return fuente[:raiz.inicio] + texto(raiz, fuente) + fuente[raiz.fin:]

    def _avisar(self, mensaje: str) -> None:
        if mensaje not in self.avisos:
            self.avisos.append(mensaje)

    # ------------------------------------------------------------ marcas
    @staticmethod
    def _nativo(nodo: Nodo, operacion: str, *operandos: Nodo) -> None:
        nodo.reemplazo = lambda t: (
            f"nativo{operacion}({', '.join(t(o).strip() for o in operandos)})")

    @staticmethod
    def _envolver(nodo: Nodo, *operaciones: str) -> None:
        nodo.envolturas += [(f"nativo{operacion}(", ")") for operacion in operaciones]

    def _como_texto(self, nodo: Nodo) -> None:
        """Lo que hace Java con el operando de una concatenación."""
        if nodo.tipo == "null":
            nodo.reemplazo = lambda _: '"null"'
        elif nodo.tipo not in ("String", "char"):
            self._envolver(nodo, "Logico" if nodo.tipo == "boolean" else "Texto")

    def _como_numeros(self, *nodos: Nodo) -> None:
        for nodo in nodos:
            if nodo.tipo == "char":
                self._envolver(nodo, "Codigo")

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

    def _campo(self, nodo: Nodo) -> str:
        """El tipo de ``base.campo`` (un nodo Nombre o AccCampo)."""
        base, campo = self._visitar(nodo.hijos[0]), nombre(nodo.hijos[2])
        if campo == "length":
            return "int"
        clase = base.replace("clase:", "")
        if base.startswith("clase:") and clase not in self.clases \
                and (clase, campo) in _CONSTANTES:
            operacion, tipo = _CONSTANTES[clase, campo]
            self._nativo(nodo, clase + operacion)
            return tipo
        return self._miembro(clase, campo, "campos") or ""

    def _llamada(self, nodo: Nodo, base: str, receptor: Optional[Nodo], metodo: str,
                 argumentos: List[Nodo]) -> str:
        clase = base.replace("clase:", "")
        propio = self._miembro(clase, metodo, "metodos")
        if propio is not None:
            retorno, parametros = propio
            self._ampliar_todos(argumentos, parametros)
            return retorno
        estatica = base.startswith("clase:")
        if metodo == "equals" and len(argumentos) == 1 and receptor is not None:
            self._nativo(nodo, "Igual", receptor, argumentos[0])
            return "boolean"
        if base == "clase:String" and metodo == "valueOf":
            self._como_texto(argumentos[0])
            nodo.reemplazo = lambda t: t(argumentos[0])
            return "String"
        if clase in ("ObjectOutputStream", "ObjectInputStream"):
            if metodo.startswith("write"):
                self._nativo(nodo, "Objetosescribir", receptor, argumentos[0])
            elif metodo.startswith("read"):
                self._nativo(nodo, "Objetosleer", receptor)
            return _DE_METODO.get(metodo, "")
        familia = clase if estatica else self.familias.get(clase, "")
        if clase not in self.clases and nativo.existe(familia, metodo):
            if familia == "Escritor":
                for argumento in argumentos:
                    if metodo in ("write", "append") and argumento.tipo == "int":
                        self._envolver(argumento, "Caracter")
                    elif argumento.tipo == "boolean":
                        self._envolver(argumento, "Logico")
            elif familia == "Math":
                self._como_numeros(*argumentos)
            operandos = argumentos if estatica else [receptor] + argumentos
            self._nativo(nodo, familia + metodo, *operandos)
        elif clase == "Scanner" and metodo.startswith("hasNext"):
            self._avisar(f"{metodo}() con el teclado no tiene equivalente directo en "
                         "Python: revisa ese ciclo en la traducción.")
        if estatica:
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

    def _no_negativo(self, nodo: Nodo, supuestas: frozenset = frozenset()) -> bool:
        """¿Se sabe que este entero nunca es negativo? Una variable local no lo es
        si ninguna de sus asignaciones puede volverla negativa."""
        nodo = sin_parentesis(nodo)
        if nodo.simbolo in ("nint", "nlong"):
            return True
        variable = nombre_simple(nodo)
        if variable is not None:
            return variable in supuestas or (
                variable in self._asignadas
                and all(valor is not None and self._no_negativo(valor, supuestas | {variable})
                        for valor in self._asignadas[variable]))
        if nodo.simbolo in ("Nombre", "AccCampo"):
            return nombre(nodo) == "length"
        if nodo.simbolo == "LlamMet":
            return len(nodo.hijos) > 3 and "length" in nodo.hijos[-4].lexemas()[-1:]
        if nodo.simbolo in ("ExpAdit", "ExpMult") and nodo.hijos[1].simbolo != "-":
            return (self._no_negativo(nodo.hijos[0], supuestas)
                    and (nodo.hijos[1].simbolo == "%"
                         or self._no_negativo(nodo.hijos[2], supuestas)))
        return False

    def _recoger_asignadas(self, metodo: Nodo) -> None:
        """Los valores que recibe cada variable local (None: no se sabe cuál)."""
        self._asignadas = {}
        for nodo in metodo.recorrer():
            if nodo.simbolo in ("Param", "CabFor", "Rec", "Catch") and nodo.hijo("Ident"):
                self._asignadas.setdefault(nombre(nodo.hijo("Ident")), []).append(None)
            elif nodo.simbolo == "Decl":
                valores = self._asignadas.setdefault(nombre(nodo.hijos[0]), [])
                if len(nodo.hijos) == 3:
                    valores.append(nodo.hijos[2])
        for nodo in metodo.recorrer():
            paso, partes = incremento(nodo), asignacion(nodo)
            variable = nombre_simple((paso or partes)[0]) if paso or partes else None
            if variable not in self._asignadas:
                continue
            if paso:
                if paso[1] == "-":
                    self._asignadas[variable].append(None)
            elif partes[1] != "%=":
                seguro = partes[1] in ("=", "+=", "*=", "/=")
                self._asignadas[variable].append(partes[2] if seguro else None)

    # ------------------------------------------------------------ conversión
    def _ampliar(self, nodo: Nodo, destino: str) -> None:
        """Donde Java convierte ``nodo`` al guardarlo en un ``destino``."""
        if (destino, nodo.tipo) in (("int", "char"), ("char", "int")):
            self._envolver(nodo, "Codigo" if destino == "int" else "Caracter")
            nodo.tipo = destino
        if destino != "double" or nodo.tipo in ("double", "null"):
            return
        interior = nodo
        while interior.token is None:
            con_texto = interior.con_texto()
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
            self._como_numeros(nodo)
            self._envolver(nodo, "Decimal")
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
        anterior, self._clase = self._clase, nombre(nodo.hijo("Ident"))
        self._hijos(nodo)
        self._clase = anterior

    def _v_Miembro(self, nodo):
        bloque = nodo.hijo("Bloque")
        self._asignadas = {}
        if bloque is None:
            tipo = _tipo_declarado(nodo.hijo("Tipo"))
            self._conservar_escaner(nodo.hijo("Tipo"))
            for decl in declaradores(nodo.hijo("ListDecl")):
                if len(decl.hijos) == 3:
                    self._visitar(decl.hijos[2])
                    self._ampliar_inicial(decl.hijos[2], tipo)
            return
        parametros = {}
        opcional = nodo.hijo("ListParamOp")
        if opcional.hijos:
            for p in opcional.hijos[0].hijos:
                if p.simbolo == "Param":
                    parametros[nombre(p.hijos[1])] = _tipo_declarado(p.hijos[0])
        segundo = nodo.hijos[1]
        self._retorno = _tipo_declarado(segundo) if segundo.simbolo == "Tipo" else ""
        self._recoger_asignadas(nodo)
        self._largos_locales = _declarados_largos(nodo)
        self._ambitos.append(parametros)
        self._visitar(bloque)
        self._ambitos.pop()

    def _v_Bloque(self, nodo):
        self._en_ambito(nodo)
        self._quitar_salto_pendiente(nodo.hijo("ListSentB").hijos)

    @staticmethod
    def _quitar_salto_pendiente(sentencias: List[Nodo]) -> None:
        """``n = sc.nextInt(); sc.nextLine();``: esa segunda lectura solo descarta el
        salto de línea, que ``input()`` ya consumió."""
        for anterior, actual in zip(sentencias, sentencias[1:]):
            llamada = actual.con_texto()[0]
            while llamada.simbolo != "LlamMet" and llamada.token is None:
                llamada = llamada.con_texto()[0]
            if llamada.lexemas()[-3:] == ["nextLine", "(", ")"] \
                    and actual.lexemas() == llamada.lexemas() + [";"] \
                    and any(l.startswith("next") and l != "nextLine"
                            for l in anterior.lexemas()):
                actual.reemplazo = lambda _: ";"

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
        self._ambitos.append({nombre(ident): "Exception"})
        self._visitar(nodo.hijo("Bloque"))
        self._ambitos.pop()

    @staticmethod
    def _conservar_escaner(tipo: Nodo) -> None:
        """Los motores omiten las variables Scanner, pero pueden ser argumentos."""
        if tipo.lexemas() == ["Scanner"]:
            tipo.reemplazo = lambda _: "Object"

    def _declarar(self, nombre: str, tipo: str) -> None:
        if self._ambitos:
            self._ambitos[-1][nombre] = tipo

    def _v_DeclVarL(self, nodo):
        declarado = _tipo_declarado(nodo.hijo("Tipo"))
        self._conservar_escaner(nodo.hijo("Tipo"))
        for decl in declaradores(nodo.hijo("ListDecl")):
            tipo = declarado
            if len(decl.hijos) == 3:
                valor = self._visitar(decl.hijos[2])
                if tipo == "var":
                    tipo = valor
                self._ampliar_inicial(decl.hijos[2], tipo)
            self._declarar(nombre(decl.hijos[0]), tipo)

    def _v_CabFor(self, nodo):
        if nodo.hijos[0].simbolo != "Tipo":
            self._hijos(nodo)
            return
        tipo = _tipo_declarado(nodo.hijos[0])
        coleccion = self._visitar(nodo.hijo("Exp"))
        if tipo == "var":
            tipo = coleccion[:-2] if coleccion.endswith("[]") else ""
        self._declarar(nombre(nodo.hijo("Ident")), tipo)

    def _v_Rec(self, nodo):
        valor, tipo = nodo.hijo("Exp"), _tipo_declarado(nodo.hijo("Tipo"))
        self._visitar(valor)
        if tipo == "LectorArchivo":
            self._envolver(valor, "Recurso")
        elif tipo in self.clases:
            self._envolver(valor, "Cerrable")
        self._declarar(nombre(nodo.hijo("Ident")), tipo)

    def _v_SentSim(self, nodo):
        primero, expresion = nodo.hijos[0].simbolo, nodo.hijo("Exp")
        if expresion is not None and primero != "throw":
            if primero == "Exp" and incremento(expresion.desnudo()):
                self._sueltos.add(id(expresion.desnudo()))
            else:
                self._separar_incremento(nodo, expresion, primero == "return")
        self._hijos(nodo)
        if primero == "return" and expresion is not None:
            self._ampliar(expresion, self._retorno)
        return ""

    def _v_SentB(self, nodo):
        if nodo.hijos[0].simbolo == "DeclVarL" \
                and len(declaradores(nodo.hijos[0].hijo("ListDecl"))) == 1:
            self._separar_incremento(nodo, nodo.hijos[0], False)
        self._hijos(nodo)

    def _v_ForUpd(self, nodo):
        for expresion in nodo.hijos[0].hijos if nodo.hijos else ():
            if incremento(expresion.desnudo()):
                self._sueltos.add(id(expresion.desnudo()))
        self._hijos(nodo)

    # ------------------------------------------------------------ x++
    def _separar_incremento(self, sentencia: Nodo, expresion: Nodo, retorna: bool) -> None:
        """``id = total++;`` → ``id = total; total++;``, si da lo mismo. Python no
        tiene ``++`` y ``:=`` solo sirve con variables simples."""
        halladas = [n for n in expresion.recorrer() if incremento(n)]
        if len(halladas) != 1 or any(
                n.simbolo in ("ExpCond", "ExpAndLog", "ExpOrLog") and len(n.hijos) > 1
                for n in expresion.recorrer()):
            return
        operando, signo, prefijo = incremento(halladas[0])
        variable = nombre(operando)
        if not _es_puro(operando) or expresion.lexemas().count(variable) != 1 \
                or self.efectos.alcanzan(expresion, variable):
            return
        self._sueltos.add(id(halladas[0]))
        antes = prefijo or retorna
        if retorna and not prefijo:
            contrario = "-" if signo == "+" else "+"
            halladas[0].reemplazo = lambda t: f"({t(operando)} {contrario} 1)"
        else:
            halladas[0].reemplazo = lambda t: t(operando)

        def separada(t):
            original = " ".join(t(h) for h in sentencia.hijos)
            paso = f"{t(operando)}{signo}{signo};"
            partes = [paso, original] if antes else [original, paso]
            junto = " ".join(partes)
            return junto if sentencia.simbolo == "SentB" else f"{{ {junto} }}"
        sentencia.reemplazo = separada

    def _incremento(self, nodo: Nodo) -> str:
        operando, signo, prefijo = incremento(nodo)
        tipo = self._visitar(operando)
        suelto = id(nodo) in self._sueltos
        if nodo.reemplazo is not None or (suelto and tipo != "char"):
            return tipo                              # los motores ya hacen x += 1
        contrario = "-" if signo == "+" else "+"

        def nuevo(t):
            x = t(operando)
            valor = (f"nativoCaracter(nativoCodigo({x}) {signo} 1)" if tipo == "char"
                     else f"{x} {signo} 1")
            if suelto:
                return f"{x} = {valor}"
            if prefijo:
                return f"({x} = {valor})"
            if tipo == "char":
                return f"nativoCaracter(nativoCodigo(({x} = {valor})) {contrario} 1)"
            return f"(({x} = {valor}) {contrario} 1)"
        nodo.reemplazo = nuevo
        return tipo

    # ------------------------------------------------------------ expresiones
    def _v_Nombre(self, nodo):
        return self._variable(nombre(nodo)) if len(nodo.hijos) == 1 else self._campo(nodo)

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
        return self._campo(nodo)

    def _v_AccArr(self, nodo):
        base = self._visitar(nodo.hijos[0])
        self._visitar(nodo.hijo("Exp"))
        return base[:-2] if base.endswith("[]") else ""

    def _v_LlamMet(self, nodo):
        primero = nodo.hijos[0]
        args = nodo.hijo("ArgsOp")
        if args is not None:
            self._visitar(args)
        argumentos = expresiones(args)
        if primero.simbolo == "LlamSal":
            self._visitar(primero)
        elif primero.simbolo == "super":
            base = self.clases[self._clase].base if self._clase in self.clases else ""
            if nodo.hijos[1].simbolo == "(":
                if base in self.clases:
                    self._ampliar_todos(argumentos, self.clases[base].constructor)
            else:
                propio = self._miembro(base, nombre(nodo.hijos[2]), "metodos")
                if propio is not None:
                    self._ampliar_todos(argumentos, propio[1])
                    return propio[0]
                return _DE_METODO.get(nombre(nodo.hijos[2]), "")
        elif primero.simbolo == "String":
            return self._llamada(
                nodo, "clase:String", None, nombre(nodo.hijos[2]), argumentos)
        elif primero.simbolo == "Nombre" and nodo.hijos[1].simbolo == "(":
            if len(primero.hijos) == 1:
                return self._llamada(nodo, self._clase, None, nombre(primero), argumentos)
            receptor = primero.hijos[0]
            return self._llamada(
                nodo, self._visitar(receptor), receptor, nombre(primero.hijos[2]), argumentos)
        else:
            return self._llamada(
                nodo, self._visitar(primero), primero, nombre(nodo.hijos[2]), argumentos)
        return ""

    def _v_LlamSal(self, nodo):
        args = nodo.hijo("ArgsOp")
        self._visitar(args)
        argumentos = expresiones(args)
        for argumento in argumentos:
            if argumento.tipo == "boolean":
                self._envolver(argumento, "Logico")
        flujo, metodo = nombre(nodo.hijo("FlujoSal")), nombre(nodo.hijo("MetSal"))
        if flujo == "err":
            self._nativo(nodo, "Error" + metodo, *argumentos)
        elif metodo != "println" and argumentos:
            self._nativo(nodo, "Salida" + metodo, *argumentos)

    def _v_NuevoObj(self, nodo):
        args = nodo.hijo("ArgsOp")
        self._visitar(args)
        argumentos = expresiones(args)
        if nodo.hijos[1].simbolo == "Scanner":
            self._nativo(nodo, "Tecladonuevo")
        if nodo.hijos[1].simbolo != "Nombre":
            return nodo.hijos[1].token.lexema
        clase = nombre(nodo.hijos[1])
        if clase in self.clases:
            self._ampliar_todos(argumentos, self.clases[clase].constructor)
        elif not argumentos:
            return clase
        elif clase in _ABRIR:
            self._nativo(nodo, "Abrir" + _ABRIR[clase], *argumentos)
        elif clase == "PrintWriter" and argumentos[0].tipo in ("String", "File"):
            self._nativo(nodo, "AbrirEscritura", argumentos[0])
        elif clase in _ENVOLTORIOS:
            nodo.reemplazo = lambda t: t(argumentos[0])
        elif clase == "File":
            self._nativo(nodo, "Filenuevo", *argumentos)
        elif clase == "LectorArchivo":
            origen = {"File": "Archivo", "String": "Texto"}.get(argumentos[0].tipo, "Flujo")
            self._nativo(nodo, self.familias[clase] + origen, argumentos[0])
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
        if incremento(nodo):
            return self._incremento(nodo)
        operador = nodo.hijos[0].simbolo
        tipo = self._visitar(nodo.hijos[1])
        if operador == "!":
            return "boolean"
        self._como_numeros(nodo.hijos[1])
        return "int" if tipo == "char" else tipo

    def _v_Conv(self, nodo):
        operando = nodo.hijos[-1]
        tipo = self._visitar(operando)
        destino = _tipo_declarado(Nodo("Tipo", nodo.hijos[1:-2]))
        if destino in ("int", "double"):
            self._como_numeros(operando)
            if tipo != destino and (destino, tipo) != ("int", "char"):
                self._envolver(operando, "Entero" if destino == "int" else "Decimal")
        elif destino == "char" and tipo != "char":
            self._envolver(operando, *(("Entero",) if tipo == "double" else ()), "Caracter")
        nodo.reemplazo = lambda t: (
            t(operando) if operando.envolturas else f"({t(operando)})")
        return destino

    def _v_ExpPost(self, nodo):
        return self._incremento(nodo) if incremento(nodo) else self._visitar(nodo.hijos[0])

    def _v_ExpMult(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        izquierda, operador, derecha = nodo.hijos
        resultado = self._comun([self._visitar(izquierda), self._visitar(derecha)])
        self._como_numeros(izquierda, derecha)
        if operador.simbolo != "*":
            self._nativo(nodo, self._division(
                operador.simbolo, resultado, izquierda, derecha,
                id(nodo) in self._contra_cero), izquierda, derecha)
        return resultado

    def _hay_largos(self, *nodos: Nodo) -> bool:
        largos = self._largos | self._largos_locales
        return any(n.simbolo == "nlong" or n.simbolo == "id" and nombre(n) in largos
                   for nodo in nodos for n in nodo.recorrer())

    def _division(self, operador: str, tipo: str, izquierda: Nodo, derecha: Nodo,
                  contra_cero: bool = False) -> str:
        """La operación de Python que da lo mismo que ``/`` o ``%`` en Java."""
        if tipo == "double":
            return "Real" if operador == "/" else "RestoDecimal"
        if tipo != "int":
            self._avisar("No se conoce el tipo de una división: se tradujo como la de "
                         "Python (con decimales).")
            return "Real" if operador == "/" else "Resto"
        largos = self._hay_largos(izquierda, derecha)
        positivos = self._no_negativo(izquierda) and self._no_negativo(derecha)
        if operador == "/":
            if positivos:
                return "Cociente"
            # un long no siempre cabe exacto en un float
            if not largos:
                return "Division"
            puros = _es_puro(izquierda) and _es_puro(derecha)
            return "DivisionLarga" if puros else "DivisionExacta"
        if positivos or contra_cero:
            return "Resto"
        divisor = sin_parentesis(derecha)
        if largos and _es_puro(izquierda) and _es_puro(derecha):
            return "RestoLargo"
        if divisor.simbolo != "nint" and _es_puro(izquierda) and _es_puro(derecha):
            return "RestoPaso"         # entre cero falla como división, igual que en Java
        return "RestoConSigno"

    def _v_ExpAdit(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        izquierda, operador, derecha = nodo.hijos
        tipos = [self._visitar(izquierda), self._visitar(derecha)]
        if operador.simbolo == "+" and "String" in tipos:
            self._como_texto(izquierda)
            self._como_texto(derecha)
            self._nativo(nodo, "Concatenar", izquierda, derecha)
            return "String"
        resultado = self._comun(tipos)
        if resultado:
            self._como_numeros(izquierda, derecha)
        return resultado

    def _bits(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        izquierda, derecha = nodo.hijos[0], nodo.hijos[2]
        tipos = [self._visitar(izquierda), self._visitar(derecha)]
        self._como_numeros(izquierda, derecha)
        if nodo.hijos[1].simbolo == ">>>":
            largo = "Largo" if self._hay_largos(izquierda) else ""
            self._nativo(nodo, "SinSigno" + largo, izquierda, derecha)
        return "boolean" if "boolean" in tipos else self._comun(tipos)

    _v_ExpDesp = _v_ExpAndBit = _v_ExpXor = _v_ExpOrBit = _bits

    def _logica(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        self._hijos(nodo)
        return "boolean"

    _v_ExpAndLog = _v_ExpOrLog = _logica

    def _comparacion(self, nodo):
        if len(nodo.hijos) == 1:
            return self._visitar(nodo.hijos[0])
        izquierda, _, derecha = nodo.hijos
        if nodo.simbolo == "ExpIgual" and sin_parentesis(derecha).lexemas() == ["0"]:
            self._contra_cero.add(id(sin_parentesis(izquierda)))
        tipos = {self._visitar(izquierda), self._visitar(derecha)}
        if "char" in tipos and tipos & {"int", "double"}:
            self._como_numeros(izquierda, derecha)
        return "boolean"

    _v_ExpRel = _v_ExpIgual = _comparacion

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
        if "null" in tipos:
            return next((t for t in tipos if t != "null"), "null")
        return tipos[0] if tipos[0] == tipos[1] else self._comun(tipos)

    def _v_Asig(self, nodo):
        izquierda, operador, derecha = asignacion(nodo)
        destino = self._visitar(izquierda)
        valor = self._visitar(derecha)
        if operador == "=":
            self._ampliar(derecha, destino)
            return destino
        if operador == "+=" and destino == "String":
            self._como_texto(derecha)
            nodo.reemplazo = lambda t: (
                f"{t(izquierda)} = nativoAcumular({t(izquierda)}, {t(derecha)})")
            return destino
        if operador == ">>>=":
            largo = "Largo" if self._hay_largos(izquierda) else ""
            nodo.reemplazo = lambda t: (
                f"{t(izquierda)} = nativoSinSigno{largo}({t(izquierda)}, {t(derecha)})")
        if operador not in ("+=", "-=", "*=", "/=", "%="):
            return destino
        self._como_numeros(derecha)
        tipo, simbolo = self._comun([destino, valor]), operador[0]
        vuelve = []                                  # int x; x *= 1.5 vuelve a truncar
        if destino in _ENTEROS and valor == "double":
            vuelve.append("Entero")
        if destino == "char":
            vuelve.append("Caracter")
        if simbolo in "/%":
            operacion = self._division(simbolo, tipo, izquierda, derecha)
            if operacion == "Real" and not vuelve:
                operacion = "RealAcumulado"
            plantilla = f"nativo{operacion}({{x}}, {{y}})"
        elif vuelve:
            plantilla = f"{{x}} {simbolo} ({{y}})"
        else:
            return destino                           # Python ya hace lo mismo
        for operacion in vuelve:
            plantilla = f"nativo{operacion}({plantilla})"
        origen = "nativoCodigo({})" if destino == "char" else "{}"
        nodo.reemplazo = lambda t: t(izquierda) + " = " + plantilla.format(
            x=origen.format(t(izquierda)), y=t(derecha))
        return destino
