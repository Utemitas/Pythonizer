"""
Reescrituras de Java a Java que se aplican antes de traducir.

Cada función devuelve ediciones ``(inicio, fin, texto)`` sobre la fuente.

* ``casts_y_anotaciones`` solo borra (rellena con espacios), así que no mueve
  líneas ni columnas: es la fuente que se analiza y cuyos errores se muestran.
* ``escaneres`` y ``calificar`` cambian longitudes: se usan únicamente en la
  pasada que genera el Python.
"""

import keyword
import re
from typing import Dict, Iterable, List, Set, Tuple

from dominio.fase1_lexico.afd.lexer import Lexer
from dominio.fase4_traduccion.preparacion.esquema import Archivo, Clase, Metodo, TIPOS_RESERVADOS, es_nombre

Edicion = Tuple[int, int, str]
Miembros = Dict[str, Tuple[bool, str]]          # nombre -> (estático, clase que lo declara)

_METODOS_LECTOR = {
    "next": "siguiente", "nextLine": "siguienteLinea",
    "nextInt": "siguienteEntero", "nextLong": "siguienteEntero",
    "nextShort": "siguienteEntero", "nextByte": "siguienteEntero",
    "nextFloat": "siguienteDecimal", "nextDouble": "siguienteDecimal",
    "nextBoolean": "siguienteBooleano",
}


def aplicar(fuente: str, ediciones: List[Edicion]) -> str:
    # de atrás hacia delante; en un mismo punto, primero el reemplazo y luego
    # la inserción, que así queda delante
    for inicio, fin, texto in sorted(ediciones, key=lambda e: (e[0], e[1]), reverse=True):
        fuente = fuente[:inicio] + texto + fuente[fin:]
    return fuente


def _fin(token) -> int:
    return token.posicion + len(token.lexema)


def _borrar(archivo: Archivo, i: int, j: int) -> Edicion:
    inicio, fin = archivo.tokens[i].posicion, _fin(archivo.tokens[j])
    return inicio, fin, re.sub(r"[^\n]", " ", archivo.fuente[inicio:fin])


def casts_y_anotaciones(archivo: Archivo, clases: Set[str]) -> List[Edicion]:
    """``(Persona) x`` y ``@Override`` no significan nada en Python."""
    ediciones = []
    total = len(archivo.tokens)
    for i in range(total):
        tipo = archivo.tipo(i)
        if tipo == "@" and es_nombre(archivo.token(i + 1)):
            j = i + 1
            while archivo.tipo(j + 1) == "." and es_nombre(archivo.token(j + 2)):
                j += 2
            if archivo.tipo(j + 1) == "(":
                j = min(archivo.cierre(j + 1), total - 1)
            ediciones.append(_borrar(archivo, i, j))
        elif tipo == "(" and es_nombre(archivo.token(i + 1)):
            anterior = archivo.token(i - 1)
            if anterior is not None and (
                    anterior.tipo in (")", "]")
                    or (anterior.lexema[:1].isalpha()
                        and anterior.tipo not in ("return", "throw", "else", "case"))):
                continue        # llamada, if (...), while (...): no es un casting
            j = i + 1
            while archivo.tipo(j + 1) == "." and es_nombre(archivo.token(j + 2)):
                j += 2
            nombre = archivo.tokens[j].lexema
            j += 1
            while archivo.tipo(j) == "[" and archivo.tipo(j + 1) == "]":
                j += 2
            siguiente = archivo.token(j + 1)
            if archivo.tipo(j) == ")" and nombre in clases and siguiente is not None and (
                    es_nombre(siguiente)
                    or siguiente.tipo in ("this", "new", "(", "cadena", "null")):
                ediciones.append(_borrar(archivo, i, j))
    return ediciones


def escaneres(archivo: Archivo) -> List[Edicion]:
    """Distingue el ``Scanner`` del teclado (que el traductor convierte en
    ``input()``) del que lee un archivo (que pasa a ser ``LectorArchivo``)."""
    de_archivo, declarados = set(), set()
    creaciones = []                              # índices de "Scanner" tras new
    for i, t in enumerate(archivo.tokens):
        if t.tipo != "Scanner":
            continue
        if archivo.tipo(i - 1) == "new" and archivo.tipo(i + 1) == "(":
            argumentos = [archivo.tipo(i + k) for k in (2, 3, 4)]
            if argumentos != ["System", ".", "in"]:
                creaciones.append(i)
                if archivo.tipo(i - 2) == "=" and es_nombre(archivo.token(i - 3)):
                    de_archivo.add(archivo.tokens[i - 3].lexema)
        elif es_nombre(archivo.token(i + 1)):
            declarados.add(archivo.tokens[i + 1].lexema)

    ediciones = [(archivo.tokens[i].posicion, _fin(archivo.tokens[i]), "LectorArchivo")
                 for i in creaciones]
    teclado = declarados - de_archivo
    for i, t in enumerate(archivo.tokens):
        if (t.tipo == "Scanner" and archivo.tipo(i - 1) != "new"
                and es_nombre(archivo.token(i + 1))
                and archivo.tokens[i + 1].lexema in de_archivo):
            ediciones.append((t.posicion, _fin(t), "LectorArchivo"))
        if not es_nombre(t) or archivo.tipo(i + 1) != ".":
            continue
        metodo = archivo.token(i + 2)
        if metodo is None:
            continue
        if t.lexema in de_archivo and metodo.lexema in _METODOS_LECTOR:
            ediciones.append((metodo.posicion, _fin(metodo), _METODOS_LECTOR[metodo.lexema]))
        elif (t.lexema in teclado and metodo.lexema == "close"
              and archivo.tipo(i + 3) == "(" and archivo.tipo(i + 4) == ")"
              and archivo.tipo(i + 5) == ";"):
            inicio = i
            while archivo.tipo(inicio - 1) == "." and archivo.token(inicio - 2) is not None:
                inicio -= 2
            ediciones.append(_borrar(archivo, inicio, i + 4))    # queda solo el ";"
    return ediciones


def nombre_valido(nombre: str) -> str:
    """``from`` o ``lambda`` son nombres normales en Java, pero no en Python."""
    return nombre + "Var" if keyword.iskeyword(nombre) else nombre


def palabras_de_python(fuente: str) -> str:
    """Cambia en toda la fuente los nombres que Python tiene reservados."""
    tokens = Lexer().lexerFuente(fuente)
    ediciones = []
    for i, token in enumerate(tokens):
        del_sistema = i > 1 and tokens[i - 2].lexema == "System"          # System.in
        if es_nombre(token) and not del_sistema and nombre_valido(token.lexema) != token.lexema:
            ediciones.append((token.posicion, _fin(token), nombre_valido(token.lexema)))
    return aplicar(fuente, ediciones)


def familia_escaner(archivos: Iterable[Archivo]) -> str:
    """Qué debe recordar el Scanner de un archivo, según lo que le pide el
    programa: las líneas, las palabras o las dos cosas."""
    usados = {texto for archivo in archivos for _, _, texto in escaneres(archivo)}
    palabras = bool(usados & set(_METODOS_LECTOR.values()) - {"siguienteLinea"})
    lineas = "siguienteLinea" in usados or any(
        t.lexema == "hasNextLine" for a in archivos for t in a.tokens)
    if palabras and lineas:
        return "EscanerMixto"
    return "EscanerPalabras" if palabras else "EscanerLineas"


# ------------------------------------------------------------ miembros sin calificar

def _es_declaracion(archivo: Archivo, k: int) -> bool:
    if archivo.tipo(k + 1) not in ("=", ";", ",", ":", ")", "["):
        return False
    anterior = archivo.token(k - 1)
    if anterior is None:
        return False
    if anterior.tipo in TIPOS_RESERVADOS or es_nombre(anterior):
        return True
    return anterior.tipo == "]" and archivo.tipo(k - 2) == "["


def _otros_declaradores(archivo: Archivo, k: int, fin: int) -> Set[int]:
    """En ``int a = 1, b, c;`` devuelve las posiciones de ``b`` y ``c``."""
    encontrados = set()
    m = k + 1
    while m < fin:
        tipo = archivo.tipo(m)
        if tipo in ("(", "[", "{"):
            m = archivo.cierre(m, fin) + 1
            continue
        if tipo in (";", ")", "]", "}", ":"):
            break
        if (tipo == "," and es_nombre(archivo.token(m + 1))
                and archivo.tipo(m + 2) in ("=", ",", ";", "[")):
            encontrados.add(m + 1)
        m += 1
    return encontrados


def _calificado(archivo: Archivo, k: int, campos: Miembros, metodos: Miembros,
                en_estatico: bool) -> List[Edicion]:
    if archivo.tipo(k - 1) == ".":
        return []
    siguiente = archivo.token(k + 1)
    if es_nombre(siguiente) or (archivo.tipo(k + 1) == "[" and archivo.tipo(k + 2) == "]"):
        return []                                # está usado como tipo
    token = archivo.tokens[k]
    if archivo.tipo(k + 1) == "(":
        if archivo.tipo(k - 1) == "new":
            return []
        miembro = metodos.get(token.lexema)
    else:
        miembro = campos.get(token.lexema)
    if miembro is None:
        return []
    estatico, clase = miembro
    if not estatico and en_estatico:
        return []
    prefijo = f"{clase}." if estatico else "this."
    return [(token.posicion, token.posicion, prefijo)]


def _calificar_metodo(archivo: Archivo, metodo: Metodo, campos: Miembros,
                      metodos: Miembros) -> List[Edicion]:
    ediciones = []
    ambitos: List[Set[str]] = [set()]
    cierre_parametros = archivo.cierre(metodo.parentesis)
    for k in range(metodo.parentesis + 1, min(cierre_parametros, len(archivo.tokens))):
        if es_nombre(archivo.token(k)) and archivo.tipo(k + 1) in (",", ")", "["):
            ambitos[0].add(archivo.tokens[k].lexema)

    pendientes: Set[str] = set()       # declaradas en for/catch/try: del bloque que sigue
    cabeceras: Set[int] = set()        # ")" que cierran esas cabeceras
    declaradores: Set[int] = set()
    fin = min(metodo.fin, len(archivo.tokens) - 1)
    for k in range(metodo.llave, fin + 1):
        tipo = archivo.tipo(k)
        if tipo == "{":
            ambitos.append(set(pendientes))
            pendientes = set()
        elif tipo == "}" and len(ambitos) > 1:
            ambitos.pop()
        elif tipo in ("for", "catch", "try") and archivo.tipo(k + 1) == "(":
            ambitos.append(set())
            cabeceras.add(archivo.cierre(k + 1))
        elif tipo == ")" and k in cabeceras:
            propias = ambitos.pop()
            if archivo.tipo(k + 1) == "{":
                pendientes |= propias
            else:
                ambitos[-1] |= propias
        elif es_nombre(archivo.token(k)):
            nombre = archivo.tokens[k].lexema
            if k in declaradores or _es_declaracion(archivo, k):
                ambitos[-1].add(nombre)
                declaradores |= _otros_declaradores(archivo, k, fin)
            elif not any(nombre in ambito for ambito in ambitos):
                ediciones += _calificado(archivo, k, campos, metodos, metodo.estatico)
    return ediciones


def calificar(archivo: Archivo, clase: Clase, campos: Miembros,
              metodos: Miembros) -> List[Edicion]:
    """Java permite escribir ``nombre`` o ``saludar()`` dentro de la clase;
    Python exige ``self.nombre`` / ``Persona.saludar()``."""
    ediciones = []
    for metodo in clase.metodos:
        ediciones += _calificar_metodo(archivo, metodo, campos, metodos)
    for campo in clase.campos.values():
        if campo.inicial and not campo.estatico:      # pasará al constructor
            for k in range(*campo.inicial):
                if es_nombre(archivo.token(k)):
                    ediciones += _calificado(archivo, k, campos, metodos, False)
    return ediciones
