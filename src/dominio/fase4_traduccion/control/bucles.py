"""
``for`` de Java con contador → ``for`` de Python sobre ``range``.

Se reescribe como un *for-each* de Java, que los dos motores ya traducen::

    for (int i = 0; i < n; i++)        →  for (int i : nativoRango(0, n, 1))
    for (int i = n; i >= 1; i -= 2)    →  for (int i : nativoRango(n, (1) - 1, -2))
    for (int i = 0; i < n && !ya; i++) →  lo mismo, con  if (!(!ya)) break;  al principio

Los que no equivalen a un ``range`` (el cuerpo mueve el contador o el límite, el
paso no es constante…) siguen siendo ``while``.
"""

from typing import List, NamedTuple, Optional, Tuple

from dominio.fase4_traduccion.arbol.arbol import (
    Nodo, asignacion, declaradores, es_bucle, incremento, nombre, nombre_simple,
    sin_parentesis,
)
from dominio.fase4_traduccion.control.efectos import EfectosDelPrograma, de

_INVERSO = {"<": ">", ">": "<", "<=": ">=", ">=": "<="}


class _Contador(NamedTuple):
    variable: str
    inicio: Nodo
    tipo: str            # "int" o "char"
    declarado: bool      # for (int i = …) y no for (i = …)


def reescribir(metodo: Nodo, programa: EfectosDelPrograma) -> None:
    """Marca los ``for`` y ``do`` de un método (nodo Miembro)."""
    for nodo in list(metodo.recorrer()):
        if not es_bucle(nodo):
            continue
        clase = nodo.hijos[0].simbolo
        if clase == "for" and nodo.hijos[2].hijos[0].simbolo == "ForInit":
            if not _a_range(nodo, metodo, programa):
                _actualizar_antes_de_continue(nodo)
        elif clase == "do":
            # en Python la condición queda al final del cuerpo
            condicion = nodo.hijo("Exp")
            _cambiar_continue(nodo.hijos[1], lambda texto, c=condicion: (
                f"{{ if (!({texto(c)})) break; continue; }}"))


def _a_range(nodo: Nodo, metodo: Nodo, programa: EfectosDelPrograma) -> bool:
    inicial, _, condicion, _, actualiza = nodo.hijos[2].hijos
    cuerpo = nodo.hijos[4]
    contador = _contador(inicial)
    paso = _paso(actualiza, contador.variable) if contador else None
    if not paso or not condicion.hijos:
        return False
    partes = _conjunciones(condicion.hijos[0])
    posicion, comparacion = next(
        ((i, c) for i, c in ((i, _limite(p, contador.variable)) for i, p in enumerate(partes))
         if c), (0, None))
    if comparacion is None:
        return False
    operador, limite = comparacion
    otras = partes[:posicion] + partes[posicion + 1:]
    if (operador[0] == "<") != (paso > 0) or limite.tipo != contador.tipo:
        return False
    if any(de(p).llama or de(p).escribe for p in partes[:posicion]):
        return False                     # se evaluarían una vez menos que en Java
    efectos = programa.completos(cuerpo)
    for parte in otras:
        efectos.unir(programa.completos(parte))
    if contador.variable in efectos.escribe:
        return False
    efectos.escribe.add(contador.variable)
    if not programa.es_estable(limite, efectos):
        return False
    if not contador.declarado and not _solo_en_sus_bucles(metodo, contador.variable):
        return False

    def cabecera(texto) -> str:
        desde, hasta = texto(contador.inicio).strip(), texto(limite).strip()
        rango = "nativoRango"
        if contador.tipo == "char":
            desde, hasta = f"nativoCodigo({desde})", f"nativoCodigo({hasta})"
            rango = "nativoRangoCaracteres"
        if "=" in operador:
            hasta = f"({hasta}) {'+' if paso > 0 else '-'} 1"
        return f"{contador.tipo} {contador.variable} : {rango}({desde}, {hasta}, {paso})"

    nodo.hijos[2].reemplazo = cabecera
    if otras:
        envoltura = Nodo("Cuerpo", [cuerpo])
        envoltura.reemplazo = lambda texto: "{ " + " ".join(
            f"if (!({texto(p)})) break;" for p in otras) + f" {texto(cuerpo)} }}"
        nodo.hijos[4] = envoltura
    return True


def _contador(inicial: Nodo) -> Optional[_Contador]:
    if not inicial.hijos:
        return None
    contenido = inicial.hijos[0]
    if contenido.simbolo == "DeclVarL":
        declarados = declaradores(contenido.hijo("ListDecl"))
        tipo = "".join(contenido.hijo("Tipo").lexemas())
        tipo = "int" if tipo in ("byte", "short", "int", "long") else tipo
        if len(declarados) != 1 or len(declarados[0].hijos) != 3 or tipo not in ("int", "char"):
            return None
        valor = declarados[0].hijos[2].hijos[0]
        if valor.tipo != tipo:
            return None
        return _Contador(nombre(declarados[0].hijos[0]), valor, tipo, True)
    if len(contenido.hijos) != 1:
        return None
    partes = asignacion(contenido.desnudo())
    if not partes or partes[1] != "=" or not nombre_simple(partes[0]):
        return None
    destino, _, valor = partes
    if destino.tipo not in ("int", "char") or valor.tipo != destino.tipo:
        return None
    return _Contador(nombre_simple(destino), valor, destino.tipo, False)


def _entero(nodo: Nodo) -> Optional[int]:
    hoja = sin_parentesis(nodo)
    if hoja.simbolo != "nint":
        return None
    try:
        return int(hoja.token.lexema.replace("_", ""), 10)
    except ValueError:
        return None


def _paso(actualiza: Nodo, variable: str) -> Optional[int]:
    """Cuánto avanza el contador en cada vuelta; None si no es constante."""
    if not actualiza.hijos or len(actualiza.hijos[0].hijos) != 1:
        return None
    expresion = actualiza.hijos[0].desnudo()
    suelto = incremento(expresion)
    if suelto:
        operando, signo, _ = suelto
        return int(signo + "1") if nombre_simple(operando) == variable else None
    partes = asignacion(expresion)
    if not partes or nombre_simple(partes[0]) != variable:
        return None
    _, operador, valor = partes
    if operador == "=":                                  # i = i + 2
        suma = valor.desnudo()
        if suma.simbolo != "ExpAdit" or nombre_simple(suma.hijos[0]) != variable:
            return None
        operador, valor = suma.hijos[1].simbolo, suma.hijos[2]
    cantidad = _entero(valor)
    if not cantidad or operador[0] not in "+-":
        return None
    return cantidad if operador[0] == "+" else -cantidad


def _conjunciones(condicion: Nodo) -> List[Nodo]:
    """``a && b && c`` → [a, b, c]"""
    nodo = condicion.desnudo()
    if nodo.simbolo == "ExpAndLog":
        return _conjunciones(nodo.hijos[0]) + [nodo.hijos[2]]
    return [condicion]


def _limite(condicion: Nodo, variable: str) -> Optional[Tuple[str, Nodo]]:
    nodo = sin_parentesis(condicion)
    if nodo.simbolo != "ExpRel":
        return None
    izquierda, operador, derecha = nodo.hijos
    if nombre_simple(izquierda) == variable:
        return operador.simbolo, derecha
    if nombre_simple(derecha) == variable:
        return _INVERSO[operador.simbolo], izquierda
    return None


def _solo_en_sus_bucles(metodo: Nodo, variable: str) -> bool:
    """Al terminar el ciclo, el contador de Java vale el límite y el de Python se
    queda en el último valor: si se usa después, no se puede cambiar."""

    def suyo(nodo: Nodo) -> bool:
        if not es_bucle(nodo) or nodo.hijos[0].simbolo != "for":
            return False
        inicial = nodo.hijos[2].hijos[0]
        contador = _contador(inicial) if inicial.simbolo == "ForInit" else None
        return contador is not None and contador.variable == variable

    for nodo in metodo.recorrer(sin_entrar_en=lambda n: suyo(n) or n.simbolo == "Decl"):
        if nodo.simbolo == "Ident" and nombre(nodo) == variable:
            return False
        if nodo.simbolo == "Decl":
            valor = nodo.hijos[2] if len(nodo.hijos) == 3 else None
            if valor and variable in valor.lexemas():
                return False
    return True


# ------------------------------------------------------------ continue
def _actualizar_antes_de_continue(nodo: Nodo) -> None:
    """Como ``while``, la actualización queda al final del cuerpo y ``continue``
    se la saltaría."""
    actualiza = nodo.hijos[2].hijos[4]
    if actualiza.hijos:
        pasos = [h for h in actualiza.hijos[0].hijos if h.simbolo == "Exp"]
        _cambiar_continue(nodo.hijos[4], lambda texto: (
            "{ " + " ".join(f"{texto(p)};" for p in pasos) + " continue; }"))


def _cambiar_continue(cuerpo: Nodo, reemplazo) -> None:
    if es_bucle(cuerpo):
        return
    for nodo in cuerpo.recorrer(sin_entrar_en=es_bucle):
        if nodo.simbolo == "SentSim" and nodo.hijos[0].simbolo == "continue":
            nodo.reemplazo = reemplazo
