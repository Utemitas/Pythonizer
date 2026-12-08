"""
Expresiones del lado derecho de una acción semántica.

Una acción tiene la forma   destino = expresión   , por ejemplo:

    {E0.trad = E1.trad + "+" + T.trad}

La expresión se convierte en un pequeño árbol (sin usar eval):

    Literal          "+"   "\\n"   0   0.0   ''
    RefAtributo      E1.trad   id.lexema   V1'.val
    Concatenacion    a + b + c

Las referencias (RefAtributo) se crean solo con el nombre escrito en el
archivo; TablaAcciones las resuelve después contra los símbolos de la
producción (posición 0 = lado izquierdo, 1..n = lado derecho).
"""

import re


_FUNCIONES_SEMANTICAS = {}


def registrar_funcion(nombre, funcion=None):
    """Registra una función reutilizable por las acciones semánticas."""
    if funcion is None:
        if callable(nombre):
            funcion_real = nombre
            _FUNCIONES_SEMANTICAS[funcion_real.__name__] = funcion_real
            return funcion_real
        def decorador(funcion_real):
            _FUNCIONES_SEMANTICAS[nombre] = funcion_real
            return funcion_real
        return decorador
    _FUNCIONES_SEMANTICAS[nombre] = funcion
    return funcion


def obtener_funcion(nombre):
    funcion = _FUNCIONES_SEMANTICAS.get(nombre)
    if funcion is None:
        raise ErrorAccionSemantica(
            f"La función semántica '{nombre}' no está registrada.")
    return funcion


class ErrorAccionSemantica(ValueError):
    """Error al leer o resolver una acción semántica."""

    def __init__(self, mensaje, linea=None):
        self.linea = linea
        prefijo = f"Línea {linea}: " if linea is not None else ""
        super().__init__(prefijo + mensaje)


def normalizar(texto):
    """Unifica los apóstrofos tipográficos (’ ‘) con el ASCII (')."""
    return texto.replace("’", "'").replace("‘", "'")


class Caracter(str):
    """Valor de un literal entre comillas simples ('', 'a').

    Se distingue de una cadena normal para que, al concatenarse en una
    traducción, conserve sus comillas:  "x = " + ''  ->  x = ''
    """

    def como_texto(self):
        return "'" + self + "'"


def a_texto(valor):
    """Cómo se ve un valor cuando forma parte de una concatenación."""
    if isinstance(valor, Caracter):
        return valor.como_texto()
    if isinstance(valor, str):
        return valor
    if isinstance(valor, (int, float)):
        return str(valor)
    raise ErrorAccionSemantica(f"No se puede concatenar el valor {valor!r}.")


# ----------------------------------------------------------------------
# Nodos de la expresión
# ----------------------------------------------------------------------
class ExpresionSemantica:
    """Nodo base. `obtener` recibe un RefAtributo y devuelve su valor."""

    def evaluar(self, obtener):
        raise NotImplementedError

    def referencias(self):
        """RefAtributo de los que depende la expresión (sus dependencias)."""
        return []


class Literal(ExpresionSemantica):
    def __init__(self, valor, texto):
        self.valor = valor
        self.texto = texto          # tal como venía en el archivo

    def evaluar(self, obtener):
        return self.valor

    def __str__(self):
        return self.texto


class RefAtributo(ExpresionSemantica):
    """Referencia `Simbolo.atributo` (E1.trad, id.lexema, V1'.val)."""

    _NUMERADO = re.compile(r"(.*?)(\d+)('*)")

    def __init__(self, nombre, atributo):
        self.nombre = nombre        # como se escribió: E1, V1', id
        self.atributo = atributo
        # se llenan al resolver contra la producción
        self.simbolo = None
        self.posicion = None

    def resolver(self, izquierda, derecha, linea=None):
        """Ubica la referencia en la producción `izquierda -> derecha`.

        Numeración: X0 es el lado izquierdo y X1, X2, ... son las
        apariciones de X en el lado derecho, en orden. Sin número, X es la
        única aparición o, si hay varias, el lado izquierdo.
        """
        simbolos = [izquierda] + list(derecha)

        if self.nombre in simbolos:
            base, indice = self.nombre, None
        else:
            coincidencia = self._NUMERADO.fullmatch(self.nombre)
            if not coincidencia:
                raise self._error("no aparece en la producción", linea)
            base = coincidencia.group(1) + coincidencia.group(3)
            indice = int(coincidencia.group(2))
            if base not in simbolos:
                raise self._error("no aparece en la producción", linea)

        en_derecha = [i + 1 for i, s in enumerate(derecha) if s == base]

        if indice is None:
            apariciones = ([0] if base == izquierda else []) + en_derecha
            if len(apariciones) == 1:
                posicion = apariciones[0]
            elif base == izquierda:
                posicion = 0
            else:
                raise self._error(
                    f"es ambiguo: {base} aparece {len(apariciones)} veces; "
                    f"usa {base}1, {base}2, ...", linea)
        elif indice == 0:
            if base != izquierda:
                raise self._error(
                    f"{base}0 se refiere al lado izquierdo, que es {izquierda}",
                    linea)
            posicion = 0
        else:
            if indice > len(en_derecha):
                raise self._error(
                    f"{base} aparece {len(en_derecha)} vez/veces en el lado derecho",
                    linea)
            posicion = en_derecha[indice - 1]

        self.simbolo = base
        self.posicion = posicion
        return self

    def _error(self, motivo, linea):
        return ErrorAccionSemantica(f"Referencia '{self}': {motivo}.", linea)

    def evaluar(self, obtener):
        return obtener(self)

    def referencias(self):
        return [self]

    def __str__(self):
        return f"{self.nombre}.{self.atributo}"


class Concatenacion(ExpresionSemantica):
    def __init__(self, partes):
        self.partes = partes

    def evaluar(self, obtener):
        return "".join(a_texto(parte.evaluar(obtener)) for parte in self.partes)

    def referencias(self):
        return [ref for parte in self.partes for ref in parte.referencias()]

    def __str__(self):
        return " + ".join(str(parte) for parte in self.partes)


class LlamadaFuncion(ExpresionSemantica):
    def __init__(self, nombre, argumentos):
        self.nombre = nombre
        self.argumentos = argumentos

    def evaluar(self, obtener):
        valores = [argumento.evaluar(obtener) for argumento in self.argumentos]
        return obtener_funcion(self.nombre)(*valores)

    def referencias(self):
        return [
            ref
            for argumento in self.argumentos
            for ref in argumento.referencias()
        ]

    def __str__(self):
        argumentos = ", ".join(str(argumento) for argumento in self.argumentos)
        return f"{self.nombre}({argumentos})"


# ----------------------------------------------------------------------
# Lectura de una acción:   Ref = termino (+ termino)*
# ----------------------------------------------------------------------
class ParserAccion:
    """Convierte el texto de una acción en (destino, expresión).

        accion   -> REF '=' expr
        expr     -> termino ( '+' termino )*
        termino  -> CADENA | CARACTER | NUMERO | REF | '(' expr ')'
    """

    _ESCAPES = {"n": "\n", "t": "\t", "\\": "\\", '"': '"', "'": "'", "0": "\0"}
    _NOMBRE = re.compile(r"[A-Za-z_][A-Za-z0-9_']*")
    _NUMERO = re.compile(r"\d+(\.\d+)?")

    def __init__(self, texto, linea=None):
        self.texto = normalizar(texto)
        self.linea = linea
        self.tokens = self._tokenizar()
        self.pos = 0

    def parsear(self):
        destino = self._esperar("REF", "Se esperaba el atributo destino (X.attr)")
        self._esperar("=", "Se esperaba '=' después del destino")
        expresion = self._expr()
        if self.pos < len(self.tokens):
            tipo, valor = self.tokens[self.pos]
            raise self._error(
                f"Sobra '{self._mostrar(tipo, valor)}'; ¿falta un '+' para concatenar?")
        return destino, expresion

    # -- tokenizador -----------------------------------------------------
    def _tokenizar(self):
        tokens, i, t = [], 0, self.texto
        while i < len(t):
            c = t[i]
            if c.isspace():
                i += 1
            elif c in "=+(),":
                tokens.append((c, c))
                i += 1
            elif c in "\"'":
                valor, i = self._leer_cadena(i)
                tokens.append(("CARACTER" if c == "'" else "CADENA", valor))
            elif c.isdigit():
                m = self._NUMERO.match(t, i)
                texto = m.group()
                tokens.append(("NUMERO", (float(texto) if m.group(1) else int(texto), texto)))
                i = m.end()
            elif c.isalpha() or c == "_":
                m = self._NOMBRE.match(t, i)
                nombre, i = m.group(), m.end()
                j = i
                while j < len(t) and t[j].isspace():
                    j += 1
                if j < len(t) and t[j] == "(":
                    tokens.append(("LLAMADA", nombre))
                    i = j
                    continue
                if i >= len(t) or t[i] != ".":
                    raise self._error(f"Se esperaba '.' después de '{nombre}' (X.attr)")
                m = re.compile(r"[A-Za-z_]\w*").match(t, i + 1)
                if not m:
                    raise self._error(f"Falta el nombre del atributo en '{nombre}.'")
                tokens.append(("REF", RefAtributo(nombre, m.group())))
                i = m.end()
            else:
                raise self._error(f"Carácter inesperado '{c}'")
        return tokens

    def _leer_cadena(self, i):
        comilla, t = self.texto[i], self.texto
        valor, i = "", i + 1
        while i < len(t) and t[i] != comilla:
            if t[i] == "\\" and i + 1 < len(t):
                valor += self._ESCAPES.get(t[i + 1], t[i + 1])
                i += 2
            else:
                valor += t[i]
                i += 1
        if i >= len(t):
            raise self._error(f"Literal sin cerrar: falta {comilla}")
        return (Caracter(valor) if comilla == "'" else valor), i + 1

    # -- parser ----------------------------------------------------------
    def _expr(self):
        partes = [self._termino()]
        while self._ver() == "+":
            self.pos += 1
            partes.append(self._termino())
        return partes[0] if len(partes) == 1 else Concatenacion(partes)

    def _termino(self):
        tipo = self._ver()
        if tipo is None:
            raise self._error("La expresión termina antes de tiempo")
        _, valor = self.tokens[self.pos]
        self.pos += 1
        if tipo == "LLAMADA":
            self._esperar("(", "Falta '(' en la llamada")
            argumentos = []
            if self._ver() != ")":
                argumentos.append(self._expr())
                while self._ver() == ",":
                    self.pos += 1
                    argumentos.append(self._expr())
            self._esperar(")", "Falta ')' en la llamada")
            return LlamadaFuncion(valor, argumentos)
        if tipo == "REF":
            return valor
        if tipo == "CADENA":
            return Literal(valor, '"' + valor.encode("unicode_escape").decode() + '"')
        if tipo == "CARACTER":
            return Literal(valor, valor.como_texto())
        if tipo == "NUMERO":
            return Literal(*valor)
        if tipo == "(":
            expresion = self._expr()
            self._esperar(")", "Falta ')'")
            return expresion
        raise self._error(f"No se esperaba '{tipo}'")

    def _ver(self):
        return self.tokens[self.pos][0] if self.pos < len(self.tokens) else None

    def _esperar(self, tipo, mensaje):
        if self._ver() != tipo:
            raise self._error(mensaje)
        valor = self.tokens[self.pos][1]
        self.pos += 1
        return valor

    @staticmethod
    def _mostrar(tipo, valor):
        if tipo == "REF":
            return str(valor)
        if tipo == "NUMERO":
            return valor[1]
        return str(valor)

    def _error(self, mensaje):
        return ErrorAccionSemantica(f"{mensaje} en {{{self.texto}}}.", self.linea)
