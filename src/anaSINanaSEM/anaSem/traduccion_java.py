"""Funciones semánticas para traducir el subconjunto Java de la gramática."""

import re

from .expresion_semantica import registrar_funcion


# Excepciones de Java con equivalente directo en Python; las demás (propias del
# programa o de javaruntime) conservan su nombre.
EXCEPCIONES_JAVA = {
    "Exception": "Exception",
    "RuntimeException": "RuntimeError",
    "ArithmeticException": "ArithmeticError",
    "NullPointerException": "AttributeError",
    "ArrayIndexOutOfBoundsException": "IndexError",
    "IndexOutOfBoundsException": "IndexError",
    "StringIndexOutOfBoundsException": "IndexError",
    "NumberFormatException": "ValueError",
    "IllegalArgumentException": "ValueError",
    "IllegalStateException": "RuntimeError",
    "ClassCastException": "TypeError",
    "UnsupportedOperationException": "NotImplementedError",
    "IOException": "OSError",
    "FileNotFoundException": "FileNotFoundError",
}


def _texto(valor):
    if valor is None:
        return ""
    return str(valor)


@registrar_funcion
def juntar(*partes):
    return "".join(_texto(parte) for parte in partes)


@registrar_funcion
def identificador_python(nombre):
    nombre = _texto(nombre).strip()
    limpio = nombre.replace("$", "").replace("_", "")
    if not limpio:
        return "var"
    return limpio


@registrar_funcion
def declaracion_scanner(tipo, declaraciones):
    if _texto(tipo).strip() == "Scanner":
        return ""
    return _texto(declaraciones).strip()


_ASIGNACION_COMPUESTA = re.compile(
    r"^([A-Za-z_$][A-Za-z0-9_$]*)\s*(\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<=|>>=|>>>=)\s*(.+)$"
)


def _descomponer_asignacion_encadenada(izquierda, op, derecha):
    coincidencia = _ASIGNACION_COMPUESTA.match(derecha)
    if not coincidencia:
        return [f"{izquierda} {op} {derecha}"]

    pasos = []
    objetivo = coincidencia.group(1)
    op_anidada = coincidencia.group(2)
    resto = coincidencia.group(3).strip()
    coincidencia_anidada = _ASIGNACION_COMPUESTA.match(resto)
    if coincidencia_anidada:
        pasos.extend(
            _descomponer_asignacion_encadenada(
                coincidencia_anidada.group(1),
                coincidencia_anidada.group(2),
                coincidencia_anidada.group(3),
            )
            or []
        )
        resultado = coincidencia_anidada.group(1)
    else:
        resultado = resto
        if not re.search(r"\b(?:and|or|not)\b", resultado):
            pasos.append(f"{objetivo} {op_anidada} {resultado}")
            resultado = objetivo

    if resultado != objetivo:
        pasos.append(f"{objetivo} {op_anidada} {resultado}")
    pasos.append(f"{izquierda} {op} {objetivo}")
    return pasos


@registrar_funcion
def literal_java(texto):
    texto = str(texto).strip()
    if texto in ("true", "false"):
        return "True" if texto == "true" else "False"
    if texto == "null":
        return "None"

    limpio = texto.replace("_", "")
    if limpio.startswith(("0x", "0X")):
        cuerpo = limpio[2:]
        if re.search(r"[pP]", cuerpo):
            codigo_hex = limpio
            if codigo_hex.endswith(("f", "F", "d", "D")):
                codigo_hex = codigo_hex[:-1]
            try:
                valor = float.fromhex(codigo_hex)
            except ValueError:
                return limpio
            return repr(valor)
        if limpio.endswith(("l", "L")):
            return "0x" + cuerpo[:-1]
        return "0x" + cuerpo
    if limpio.startswith(("0b", "0B")):
        if limpio.endswith(("l", "L")):
            limpio = limpio[:-1]
        return "0b" + limpio[2:]
    if len(limpio) > 1 and limpio.startswith("0"):
        octal = limpio.rstrip("lLdDfF")
        if all(c in "01234567" for c in octal):
            return "0o" + octal[1:]

    for sufijo in ("l", "L", "f", "F", "d", "D"):
        if limpio.endswith(sufijo):
            limpio = limpio[:-1]
            break

    if limpio.startswith(('"', "'")):
        comilla = limpio[0]
        contenido = limpio[1:-1]
        contenido = re.sub(
            r"\\u([0-9a-fA-F]{4})",
            lambda coincidencia: chr(int(coincidencia.group(1), 16)),
            contenido,
        )
        contenido = contenido.replace("\\\\", "\\")
        contenido = contenido.replace("\\\"", '"').replace("\\'", "'")
        contenido = contenido.replace("\\n", "\n").replace("\\t", "\t")
        contenido = contenido.replace("\\r", "\r").replace("\\b", "\b")
        contenido = contenido.replace("\\f", "\f")
        if comilla == "'":
            return repr(contenido)
        return repr(contenido)
    return limpio


@registrar_funcion
def operador_java(op, izquierda, derecha):
    op = str(op)
    traduccion = {
        "&&": " and ",
        "||": " or ",
        "or_log": " or ",
        "or_bit": " | ",
        "or_asig": " |= ",
        "&=": " &= ",
        "^=": " ^= ",
        "<<=": " <<= ",
        ">>=": " >>= ",
        ">>>=": " >>= ",
        ">>>": " >> ",
        "!=": " != ",
        "==": " == ",
        "+": " + ",
        "-": " - ",
        "*": " * ",
        "/": " / ",
        "%": " % ",
        "=": " = ",
        "+=": " += ",
        "-=": " -= ",
        "*=": " *= ",
        "/=": " /= ",
        "%=": " %= ",
        "&": " & ",
        "^": " ^ ",
        "<<": " << ",
        ">>": " >> ",
    }
    izquierda = _texto(izquierda).strip()
    derecha = _texto(derecha).strip()

    if op == "+":
        return _suma_java(izquierda, derecha)
    if op == ">>>":
        return f"(({izquierda} & 0xffffffffffffffff) >> {derecha})"
    if op == ">>>=":
        op_python = " >>>= "
        return f"{izquierda}{op_python}{derecha}"
    if op == "!":
        return f"not {derecha}"

    if op in ("=" , "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=", "<<=", ">>=", ">>>="):
        if re.search(r"(?:\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<=|>>=|>>>=|(?<![=!<>])=(?![=]))", derecha):
            anidada = _SUMA_ASIGNADA.match(derecha)
            if anidada:                  # a = b += c: primero la de dentro
                return f"{derecha}\n{izquierda} {op} {anidada.group(1)}"
            pasos = _descomponer_asignacion_encadenada(izquierda, op, derecha)
            if pasos:
                return "\n".join(pasos)
        elif op == "+=" and not _es_cadena(derecha):
            # el destino puede ser un texto: Python no le añade un número
            return f"{izquierda} = javaSuma({izquierda}, {derecha})"
        if op == ">>>=":
            return (
                f"{izquierda} = (({izquierda} & 0xffffffffffffffff) >> "
                f"{derecha})"
            )

    return f"{izquierda}{traduccion.get(op, ' ' + op + ' ')}{derecha}"


@registrar_funcion
def tipo_java(tipo):
    tipo = str(tipo).strip()
    tipos = {
        "byte": "int",
        "short": "int",
        "int": "int",
        "long": "int",
        "float": "float",
        "double": "float",
        "char": "str",
        "boolean": "bool",
        "String": "str",
        "Scanner": "Scanner",
        "Object": "object",
        "var": "object",
    }
    return tipos.get(tipo, tipo)


@registrar_funcion
def declaracion_java(nombre, inicial):
    nombre = _texto(nombre).strip()
    inicial = _texto(inicial).strip()
    if not inicial:
        return f"{nombre} = None"
    return f"{nombre} = {inicial}"


@registrar_funcion
def bloque_java(contenido):
    contenido = _texto(contenido)
    if not contenido:
        return "pass"
    sangrado = "\n".join(
        ("    " + linea if linea else "")
        for linea in contenido.rstrip().splitlines()
    )
    return sangrado


@registrar_funcion
def java_if(condicion, verdadero, falso=""):
    codigo = f"if {condicion}:\n{bloque_java(verdadero)}"
    if falso:
        contenido = _texto(falso)
        if contenido.startswith("if "):
            codigo += "\nel" + contenido
        else:
            codigo += "\nelse:\n" + bloque_java(contenido)
    return codigo


@registrar_funcion
def java_while(condicion, cuerpo):
    return f"while {condicion}:\n{bloque_java(cuerpo)}"


@registrar_funcion
def java_do_while(condicion, cuerpo):
    contenido = juntar(cuerpo, "\nif not (", condicion, "):\n    break")
    return f"while True:\n{bloque_java(contenido)}"


@registrar_funcion
def java_for(inicio, condicion, actualiza, cuerpo):
    inicio = _texto(inicio).strip()
    condicion = _texto(condicion).strip()
    actualiza = _texto(actualiza).strip()
    if ":" in inicio:
        variable, iterable = (parte.strip() for parte in inicio.split(":", 1))
        return f"for {variable} in {iterable}:\n{bloque_java(cuerpo)}"

    inicio = re.sub(
        r"^(?:byte|short|int|long|float|double|char|boolean|String|var)\s+",
        "",
        inicio,
    )
    inicio = _una_por_linea(inicio)
    actualiza = _una_por_linea(actualiza)
    cabecera = []
    if inicio:
        cabecera.append(inicio)
    if not condicion:
        condicion = "True"
    return (
        f"{inicio}\n" if inicio else ""
        + f"while {condicion}:\n"
        + bloque_java(juntar(cuerpo, ("\n" + actualiza if actualiza else "")))
    )


@registrar_funcion
def java_for_cab(cabecera, cuerpo):
    cabecera = _texto(cabecera).strip()
    if " : " in cabecera:
        variable, iterable = (parte.strip() for parte in cabecera.split(" : ", 1))
        return f"for {variable} in {iterable}:\n{bloque_java(cuerpo)}"
    partes = cabecera.split("|")
    inicio = partes[0].strip() if len(partes) > 0 else ""
    condicion = partes[1].strip() if len(partes) > 1 else ""
    actualiza = partes[2].strip() if len(partes) > 2 else ""
    inicio = re.sub(
        r"^(?:byte|short|int|long|float|double|char|boolean|String|var)\s+",
        "",
        inicio,
    )
    inicio = _una_por_linea(inicio)
    actualiza = _una_por_linea(actualiza)
    if not condicion:
        condicion = "True"
    codigo = (inicio + "\n") if inicio else ""
    codigo += f"while {condicion}:\n"
    codigo += bloque_java(juntar(cuerpo, "\n" + actualiza if actualiza else ""))
    return codigo


@registrar_funcion
def java_postfijo(expresion, operador):
    operador = str(operador)
    delta = "1"
    return f"{expresion} += {delta}" if operador == "++" else f"{expresion} -= {delta}"


@registrar_funcion
def java_ternario(condicion, verdadero, falso):
    return f"({verdadero} if {condicion} else {falso})"


@registrar_funcion
def java_unario(op, expresion):
    op = _texto(op).strip()
    expresion = _texto(expresion).strip()
    if op == "!":
        return f"not {expresion}"
    if op == "~":
        return f"~{expresion}"
    if op in ("+", "-"):
        return f"{op}{expresion}"
    return f"{op}{expresion}"


@registrar_funcion
def java_print(argumentos="", cadena_newline=""):
    argumentos = _texto(argumentos).strip()
    if cadena_newline:
        argumentos = juntar(argumentos, cadena_newline)
    if not argumentos:
        argumentos = '""'
    return f"print({argumentos})"


@registrar_funcion
def java_println(argumentos="", cadena_newline=""):
    return java_print(argumentos, cadena_newline)


@registrar_funcion
def java_printf(formato, argumentos=""):
    formato = _texto(formato).strip()
    argumentos = _texto(argumentos).strip()
    if argumentos:
        return f"print({formato} % ({argumentos}))"
    return f"print({formato})"


def _una_por_linea(sentencias):
    """``i = 0, j = 1`` de un ``for`` pasa a ser una sentencia por línea."""
    return "\n".join(_partes_suma(sentencias, ",")) if sentencias else ""


def _partes_suma(texto, separador="+"):
    """Separa por los "+" (u otro ``separador``) que no están dentro de cadenas
    ni de paréntesis."""
    partes = []
    inicio = 0
    comilla = None
    escape = False
    profundidad = 0
    texto = _texto(texto)
    for i, caracter in enumerate(texto):
        if escape:
            escape = False
            continue
        if caracter == "\\" and comilla:
            escape = True
            continue
        if comilla:
            if caracter == comilla:
                comilla = None
            continue
        if caracter in ("\"", "'"):
            comilla = caracter
        elif caracter in "([{":
            profundidad += 1
        elif caracter in ")]}":
            profundidad -= 1
        elif caracter == separador and profundidad == 0:
            partes.append(texto[inicio:i].strip())
            inicio = i + 1
    partes.append(texto[inicio:].strip())
    return partes


_LITERAL_CADENA = re.compile(r"""^(?:'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")$""")


def _es_cadena(expresion):
    """True si la expresión es con seguridad un texto."""
    return any(
        _LITERAL_CADENA.match(parte)
        or (parte.startswith(("str(", "javaTexto(")) and parte.endswith(")"))
        for parte in _partes_suma(expresion)
    )


_LITERAL_NUMERO = re.compile(
    r"^-?(?:0[xX][0-9a-fA-F]+|0[bB][01]+|0o[0-7]+|(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)$")


def _es_numero(expresion):
    """True si la expresión es una suma de números escritos tal cual."""
    return all(_LITERAL_NUMERO.match(parte) for parte in _partes_suma(expresion))


def _suma_java(izquierda, derecha):
    """El ``+`` de Java: suma números y, si hay un texto, convierte el otro
    operando. Cuando no se sabe qué son, se decide al ejecutar."""
    cadena_izq, cadena_der = _es_cadena(izquierda), _es_cadena(derecha)
    if cadena_izq or cadena_der:
        if not cadena_izq:
            izquierda = f"javaTexto({izquierda})"
        if not cadena_der:
            derecha = f"javaTexto({derecha})"
        return f"{izquierda} + {derecha}"
    if _es_numero(izquierda) and _es_numero(derecha):
        return f"{izquierda} + {derecha}"
    return f"javaSuma({izquierda}, {derecha})"


_SUMA_ASIGNADA = re.compile(r"^([A-Za-z_]\w*) = javaSuma\(\1, .*\)$", re.S)


_ASIGNACION_SIMPLE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=(?!=)\s*(.+)$", re.S)


@registrar_funcion
def java_parentesis(expresion):
    """Una asignación entre paréntesis (``(linea = br.readLine()) != null``)
    solo existe en Python con el operador ``:=``."""
    expresion = _texto(expresion)
    coincidencia = _ASIGNACION_SIMPLE.match(expresion.strip())
    if coincidencia:
        return f"({coincidencia.group(1)} := {coincidencia.group(2)})"
    return f"({expresion})"


@registrar_funcion
def java_concat_izq_nombre(nombre, resto):
    return f"{nombre}{resto}"


@registrar_funcion
def java_array(largo_o_elementos="", lista=None):
    if lista is not None:
        return f"[{lista}]"
    return f"[None] * {largo_o_elementos}"


@registrar_funcion
def java_array_literal(elementos):
    return f"[{_texto(elementos).strip()}]"


@registrar_funcion
def java_switch(expresion, casos):
    expresion = _texto(expresion).strip()
    casos = _texto(casos)
    bloques = re.split(r"(?m)^# (case .+|default)\s*$", casos)
    if len(bloques) == 1:
        return f"# switch({expresion})"

    codigo = ""
    for i in range(1, len(bloques), 2):
        etiqueta = bloques[i].strip()
        cuerpo = bloques[i + 1].strip() if i + 1 < len(bloques) else ""
        if etiqueta.startswith("case "):
            valor = etiqueta[5:].strip()
            prefijo = "if" if not codigo else "elif"
            codigo += f"{prefijo} {expresion} == {valor}:\n"
        else:
            codigo += "else:\n"
        cuerpo = re.sub(r"(?m)^\s*break\s*$", "", cuerpo)
        codigo += bloque_java(cuerpo)
        codigo += "\n"
    return codigo.rstrip()


@registrar_funcion
def java_llamada(nombre_objeto, metodo, argumentos=""):
    nombre_objeto = _texto(nombre_objeto).strip()
    metodo = _texto(metodo).strip()
    argumentos = _texto(argumentos).strip()
    if metodo == "getMessage" and not argumentos:
        return f"str({nombre_objeto})"
    if metodo == "printStackTrace" and not argumentos:
        return f"printStackTrace({nombre_objeto})"
    if nombre_objeto == "str" and metodo == "valueOf":
        return f"str({argumentos})"
    if metodo == "equals":
        return f"{nombre_objeto} == {argumentos}" if argumentos else f"{nombre_objeto} == None"
    if metodo == "length" and not argumentos:
        return f"len({nombre_objeto})"
    if metodo == "nextLine":
        return "input()"
    if metodo in ("nextInt", "nextLong", "nextShort", "nextByte"):
        return "int(input())"
    if metodo in ("nextFloat", "nextDouble"):
        return "float(input())"
    if metodo == "nextBoolean":
        return "input().lower() == 'true'"
    if metodo == "next":
        return "input().split()[0]"
    llamada = f"{nombre_objeto}.{metodo}"
    return f"{llamada}({argumentos})" if argumentos or metodo not in ("",) else f"{llamada}()"


@registrar_funcion
def java_llamada_nombre(nombre, argumentos=""):
    nombre = _texto(nombre).strip()
    argumentos = _texto(argumentos).strip()
    if nombre.startswith("len(") and nombre.endswith(")") and not argumentos:
        return nombre  # s.length(): el acceso al nombre ya se tradujo a len(s)
    if nombre == "String.valueOf" or nombre == "str.valueOf":
        return f"str({argumentos})"
    if "." not in nombre:
        return f"{nombre}({argumentos})" if argumentos else f"{nombre}()"
    objeto, metodo = nombre.rsplit(".", 1)
    return java_llamada(objeto, metodo, argumentos)


@registrar_funcion
def java_campo(nombre_objeto, campo):
    nombre_objeto = _texto(nombre_objeto).strip()
    campo = _texto(campo).strip()
    if campo == "length":
        return f"len({nombre_objeto})"
    if campo == "equals":
        return f"{nombre_objeto}.__eq__"
    return f"{nombre_objeto}.{campo}"


@registrar_funcion
def java_acceso_nombre(nombre, campo):
    nombre = _texto(nombre).strip()
    campo = _texto(campo).strip()
    if campo == "length":
        return f"len({nombre})"
    if campo == "equals":
        return f"{nombre}.equals"
    return f"{nombre}.{campo}"


@registrar_funcion
def java_clase(nombre, cuerpo, base=""):
    nombre = _texto(nombre).strip()
    cuerpo = _texto(cuerpo).strip()
    patron_constructor = rf"(?m)^def {re.escape(nombre)}\(([^)]*)\):"

    def reemplazar_constructor(coincidencia):
        parametros = coincidencia.group(1).strip()
        if parametros == "self":
            parametros = ""
        elif parametros.startswith("self, "):
            parametros = parametros[len("self, "):]
        if parametros:
            return f"def __init__(self, {parametros}):"
        return "def __init__(self):"

    cuerpo = re.sub(patron_constructor, reemplazar_constructor, cuerpo)
    cuerpo = re.sub(
        r"(?m)^def __init__\(self\):",
        "def __init__(self):",
        cuerpo,
    )
    base = _texto(base).strip()
    if base:
        base = f"({EXCEPCIONES_JAVA.get(base, base)})"
    return f"class {nombre}{base}:\n{bloque_java(cuerpo)}"


@registrar_funcion
def java_clases(anteriores, clase):
    return "\n\n".join(parte for parte in (_texto(anteriores), _texto(clase)) if parte)


_CLASE_PYTHON = re.compile(r"(?m)^class ([^\s(:]+)")


@registrar_funcion
def java_programa(clases):
    """Une las clases del archivo; el arranque va una sola vez y solo si alguna
    tiene ``static void main``."""
    clases = _texto(clases)
    cabeceras = list(_CLASE_PYTHON.finditer(clases))
    for i, cabecera in enumerate(cabeceras):
        fin = cabeceras[i + 1].start() if i + 1 < len(cabeceras) else len(clases)
        if re.search(r"(?m)^    @staticmethod\n    def main\(", clases[cabecera.start():fin]):
            nombre = cabecera.group(1)
            return (
                f"import sys\n\n{clases}"
                f"\n\nif __name__ == \"__main__\":\n"
                f"    {nombre}.main(sys.argv[1:] if hasattr(sys, \"argv\") else [])"
            )
    return clases


@registrar_funcion
def java_with(recursos, cuerpo):
    return f"with {recursos}:\n{bloque_java(cuerpo)}"


@registrar_funcion
def java_metodo(nombre, parametros="", cuerpo=""):
    nombre = _texto(nombre).strip()
    parametros = _texto(parametros).strip()
    cuerpo = _texto(cuerpo).strip()
    if parametros:
        firma = f"{nombre}({parametros})"
    else:
        firma = f"{nombre}()"
    return f"def {firma}:\n{bloque_java(cuerpo)}"


@registrar_funcion
def java_metodo_mod(modificadores, nombre, parametros="", cuerpo=""):
    modificadores = _texto(modificadores)
    nombre = identificador_python(nombre)
    parametros = _texto(parametros).strip()
    cuerpo = _texto(cuerpo).strip()

    if "static" in modificadores:
        firma_parametros = parametros
    elif parametros:
        firma_parametros = f"self, {parametros}"
    else:
        firma_parametros = "self"

    firma = f"{nombre}({firma_parametros})"
    prefijo = "@staticmethod\n" if "static" in modificadores else ""
    return f"{prefijo}def {firma}:\n{bloque_java(cuerpo)}"


@registrar_funcion
def java_nuevo_objeto(nombre, argumentos=""):
    nombre = _texto(nombre).strip()
    argumentos = _texto(argumentos).strip()
    nombre_python = "object" if nombre == "Object" else nombre
    return f"{nombre_python}({argumentos})"


@registrar_funcion
def java_nuevo_arreglo(tipo, dimensiones, elementos=""):
    tipo = _texto(tipo).strip()
    dimensiones = _texto(dimensiones).strip()
    elementos = _texto(elementos).strip()
    if elementos:
        return elementos
    partes = [
        parte.strip()
        for parte in re.split(r"\s*\*\s*", dimensiones)
        if parte.strip()
    ]
    if not partes:
        partes = [dimensiones] if dimensiones else ["0"]

    # como en Java, los arreglos numéricos nacen en cero y los booleanos en false
    inicial = {"int": "0", "float": "0.0", "bool": "False"}.get(tipo, "None")
    resultado = f"[{inicial}] * {partes[-1]}"
    for parte in reversed(partes[:-1]):
        resultado = f"[{resultado} for _ in range({parte})]"
    return resultado


@registrar_funcion
def java_try(cuerpo, manejadores="", final=""):
    codigo = "try:\n" + bloque_java(cuerpo)
    if manejadores:
        codigo += "\n" + _texto(manejadores)
    if final:
        codigo += "\nfinally:\n" + bloque_java(final)
    return codigo


@registrar_funcion
def java_catch(tipo, nombre, cuerpo):
    tipo = _texto(tipo).strip()
    nombre = _texto(nombre).strip()
    nombres = [parte.strip() for parte in (tipo or "Exception").split("|")]
    nombres = list(dict.fromkeys(EXCEPCIONES_JAVA.get(n, n) for n in nombres))
    excepcion = nombres[0] if len(nombres) == 1 else f"({', '.join(nombres)})"
    asignacion = f" as {nombre}" if nombre else ""
    return f"except {excepcion}{asignacion}:\n{bloque_java(cuerpo)}"
