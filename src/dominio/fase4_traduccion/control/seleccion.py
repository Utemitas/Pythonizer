"""
``switch`` de Java → la forma que se traduce directamente a ``match``.

En ``match`` cada caso termina solo y no existe ``break``. Aquí el ``switch`` se
reescribe (Java → Java) para que diga lo mismo sin depender de ellos::

    case 1: case 2: a(); break;         case 1 | 2: a();
    case 3: b();                   →    case 3: b(); c();
    default: c();                       default: c();

* los casos sin cuerpo se juntan con el siguiente;
* el que no termina en ``break`` continúa con el cuerpo de los siguientes;
* ``if (x) break; resto`` pasa a ser ``if (!(x)) { resto }``;
* ``default`` va al final y las constantes locales se cambian por su valor, porque
  ``case LIMITE:`` en Python no compara: captura.
"""

import re
from typing import Callable, Dict, List

from dominio.fase4_traduccion.arbol.arbol import Nodo, declaradores, es_bucle, nombre

_ARITMETICA = re.compile(r"^[\d\s()+*&|^<>~%-]+$")


class _BreakInterno(Exception):
    """Hay un ``break`` donde no se puede quitar (dentro de un ``try``)."""


def reescribir(metodo: Nodo, avisos: List[str]) -> None:
    """Marca los ``switch`` de un método (nodo Miembro)."""
    constantes = _constantes(metodo)
    for nodo in list(metodo.recorrer()):
        if nodo.simbolo == "SentSwitch" and nodo.hijo("GpsSwitch") is not None:
            nodo.reemplazo = lambda texto, n=nodo: _switch(n, texto, constantes, avisos)


def _constantes(metodo: Nodo) -> Dict[str, str]:
    """``final int LIMITE = 3;`` → {"LIMITE": "3"}"""
    halladas: Dict[str, str] = {}
    for nodo in metodo.recorrer():
        if nodo.simbolo == "DeclVarL" and nodo.hijos[0].simbolo == "final":
            for decl in declaradores(nodo.hijo("ListDecl")):
                if len(decl.hijos) != 3:
                    continue
                valor = _etiqueta(decl.hijos[2], lambda _: "", halladas)
                if valor and not valor[0].isidentifier():
                    halladas[nombre(decl.hijos[0])] = valor
    return halladas


def _etiqueta(expresion: Nodo, texto: Callable, constantes: Dict[str, str]) -> str:
    hoja = expresion.desnudo()
    if hoja.token is not None:
        return constantes.get(hoja.token.lexema, hoja.token.lexema)
    escrito = " ".join(constantes.get(l, l) for l in expresion.lexemas())
    if _ARITMETICA.match(escrito):           # case 1 + 2: solo números y operadores
        return str(eval(escrito, {"__builtins__": {}}))
    return texto(expresion)


def _switch(nodo: Nodo, texto: Callable, constantes: Dict[str, str],
            avisos: List[str]) -> str:
    grupos = nodo.hijo("GpsSwitch").hijos
    cuerpos = [g.hijo("ListSentB").hijos for g in grupos]
    try:
        escribir, envuelto = _sin_break, False
        bloques = _bloques(grupos, cuerpos, texto, constantes, escribir)
    except _BreakInterno:
        envuelto = True
        bloques = _bloques(grupos, cuerpos, texto, constantes, _con_break)
        if any(n.simbolo == "continue" for n in nodo.recorrer(sin_entrar_en=es_bucle)):
            avisos.append("Un switch mezcla continue con un break dentro de try: "
                          "revisa ese match en la traducción.")
    selector = texto(nodo.hijo("Exp"))
    resultado = f"switch ({selector}) {{ {' '.join(bloques)} }}"
    # el break que no se pudo quitar sale de un ciclo de una sola vuelta
    return f"while (true) {{ {resultado} break; }}" if envuelto else resultado


def _bloques(grupos, cuerpos, texto, constantes, escribir) -> List[str]:
    bloques, omision, etiquetas, es_omision = [], "", [], False
    for i, grupo in enumerate(grupos):
        etiqueta = grupo.hijo("EtqSwitch")
        if etiqueta.hijos[0].simbolo == "default":
            es_omision = True
        else:
            etiquetas.append(_etiqueta(etiqueta.hijos[1], texto, constantes))
        if not cuerpos[i] and i + 1 < len(grupos):
            continue
        sentencias = [s for cuerpo in cuerpos[i:] for s in cuerpo]
        codigo = escribir(sentencias, texto)
        if es_omision:                        # case 5: default: es solo default
            omision = f"default: {codigo}"
        else:
            bloques.append(f"case {' | '.join(etiquetas)}: {codigo}")
        etiquetas, es_omision = [], False
    return bloques + [omision] if omision else bloques


# ------------------------------------------------------------ sentencias
def _nucleo(sentencia: Nodo) -> Nodo:
    """La sentencia concreta bajo SentB → Sent → SentCer → SentSim."""
    nodo = sentencia
    while nodo.simbolo in ("SentB", "Sent", "SentCer", "SentAb", "SentSim") \
            and len(nodo.hijos) == 1 and nodo.hijos[0].token is None:
        nodo = nodo.hijos[0]
    return nodo


def _tiene_break(nodo: Nodo) -> bool:
    """Un ``break`` de este switch, no de un ciclo o switch de dentro."""
    def ajeno(n):
        return es_bucle(n) or n.simbolo == "SentSwitch"
    return not ajeno(nodo) and any(
        n.simbolo == "break" for n in nodo.recorrer(sin_entrar_en=ajeno))


def _termina(nodo: Nodo) -> bool:
    """¿Nunca se ejecuta lo que sigue a esta sentencia?"""
    nodo = _nucleo(nodo)
    primero = nodo.hijos[0].simbolo if nodo.hijos else ""
    if nodo.simbolo == "SentSim":
        return primero in ("return", "throw", "continue", "break")
    if nodo.simbolo == "Bloque":
        return any(_termina(s) for s in nodo.hijo("ListSentB").hijos)
    if primero == "if" and len(nodo.hijos) == 7:
        return _termina(nodo.hijos[4]) and _termina(nodo.hijos[6])
    return False


def _sin_break(sentencias: List[Nodo], texto: Callable) -> str:
    partes = []
    for i, sentencia in enumerate(sentencias):
        nodo, resto = _nucleo(sentencia), sentencias[i + 1:]
        if _tiene_break(nodo):
            if nodo.simbolo == "SentSim":
                break
            if nodo.simbolo == "Bloque":
                partes.append(_sin_break(nodo.hijo("ListSentB").hijos + resto, texto))
            elif nodo.hijos[0].simbolo == "if":
                condicion = texto(nodo.hijos[2])
                si = _sin_break([nodo.hijos[4]] + resto, texto)
                otro = [nodo.hijos[6]] if len(nodo.hijos) == 7 else []
                no = _sin_break(otro + resto, texto)
                if si:
                    partes.append(f"if ({condicion}) {{ {si} }}"
                                  + (f" else {{ {no} }}" if no else ""))
                else:
                    partes.append(f"if (!({condicion})) {{ {no} }}")
            else:
                raise _BreakInterno
            break
        partes.append(texto(sentencia))
        if _termina(nodo):
            break
    return " ".join(p for p in partes if p)


def _con_break(sentencias: List[Nodo], texto: Callable) -> str:
    partes = []
    for sentencia in sentencias:
        partes.append(texto(sentencia))
        if _termina(sentencia):
            break
    return " ".join(partes)
