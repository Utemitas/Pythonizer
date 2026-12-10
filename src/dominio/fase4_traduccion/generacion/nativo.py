"""
Última fase: de las operaciones intermedias a Python sin biblioteca de apoyo.

Las pasadas anteriores conocen los tipos de Java y dejan marcadas las operaciones
que Python escribe de otra forma como llamadas ``nativo…(operandos)``, que los dos
motores copian tal cual. Aquí cada una se cambia por su plantilla, con tipos,
funciones y módulos estándar de Python::

    nativoDivision(a, b)               →  int(a / b)
    nativoStringsubstring(s, 1, 3)     →  s[1:3]
    nativoLectorreadLine(r)            →  next((linea.rstrip('\\n') for linea in r), None)

Se trabaja sobre el árbol (``ast``) del Python generado, así que los paréntesis
necesarios salen solos y un resultado inválido se detecta antes de guardarlo.
"""

import ast
import builtins
import copy
from typing import Dict, Iterable, List, Tuple

MODULOS = ("contextlib", "fractions", "math", "pathlib", "pickle", "random", "re", "sys", "traceback")

EXCEPCIONES = {
    "RuntimeException": "RuntimeError", "IllegalStateException": "RuntimeError",
    "ArithmeticException": "ArithmeticError", "NullPointerException": "AttributeError",
    "ArrayIndexOutOfBoundsException": "IndexError",
    "IndexOutOfBoundsException": "IndexError",
    "StringIndexOutOfBoundsException": "IndexError",
    "NumberFormatException": "ValueError", "IllegalArgumentException": "ValueError",
    "ClassCastException": "TypeError", "UnsupportedOperationException": "NotImplementedError",
    "IOException": "OSError", "FileNotFoundException": "FileNotFoundError",
    "EOFException": "EOFError", "ClassNotFoundException": "ImportError",
}
TIPOS_JAVA = set(EXCEPCIONES) | {
    "String", "Object", "Character", "Exception", "Integer", "Long", "Float", "Double",
    "Boolean", "Scanner", "LectorArchivo", "File", "FileReader", "FileWriter",
    "BufferedReader", "BufferedWriter", "PrintWriter", "FileInputStream",
    "FileOutputStream", "ObjectInputStream", "ObjectOutputStream",
}

# El Scanner de un archivo es una lista con lo que falta por leer. Qué contiene
# depende de los métodos que use el programa: líneas, palabras o (si los mezcla)
# trozos de texto, espacios y saltos de línea.
_PALABRA_MIXTA = "next(p for p in iter(lambda: _0.pop(0), None) if p.strip())"
_SIGUIENTE_MIXTA = "next((p for p in _0 if p.strip()), '')"
_DECIMAL = r"re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?', {}) is not None"


def _escaner(nuevo: str, palabra: str, mirar: str) -> Dict[str, Tuple[str, ...]]:
    return {
        "Archivo": (nuevo.format("_0.read_text('utf-8')"),),
        "Texto": (nuevo.format("_0"),),
        "Flujo": (nuevo.format("_0.read()"),),
        "siguiente": (palabra,),
        "siguienteEntero": (f"int({palabra})",),
        "siguienteDecimal": (f"float({palabra})",),
        "siguienteBooleano": (f"{palabra}.lower() == 'true'",),
        "hasNextInt": (f"{mirar}.lstrip('+-').isdigit()",),
        "hasNextDouble": (_DECIMAL.format(mirar),),
        "hasNextLine": ("len(_0) > 0",),
        "close": ("_0.clear()",),
    }


_ESCRITOR = {
    "write": ("_0.write(_1)",), "append": ("_0.write(_1)",),
    "newLine": ("_0.write('\\n')",),
    "print": ("print(_1, end='', file=_0)",),
    "println": ("print(file=_0)", "print(_1, file=_0)"),
}

# operación -> una plantilla por cantidad de operandos (la última es la de más)
_FAMILIAS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "": {
        "Texto": ("str(_0)",), "Logico": ("str(_0).lower()",),
        "Concatenar": ("_0 + _1",), "Igual": ("_0 == _1",),
        "Acumular": ("_0 + _1",), "RealAcumulado": ("_0 / _1",),
        "Codigo": ("ord(_0)",), "Caracter": ("chr(_0)",),
        "Entero": ("int(_0)",), "Decimal": ("float(_0)",),
        "Cociente": ("_0 // _1",), "Division": ("int(_0 / _1)",), "Real": ("_0 / _1",),
        "DivisionLarga": ("_0 // _1 if (_0 < 0) == (_1 < 0) else -(-_0 // _1)",),
        "DivisionExacta": ("int(fractions.Fraction(_0, _1))",),
        "RestoLargo": ("abs(_0) % abs(_1) * (-1 if _0 < 0 else 1)",),
        "SinSigno": ("(_0 & 0xFFFFFFFF) >> _1",),
        "SinSignoLargo": ("(_0 & 0xFFFFFFFFFFFFFFFF) >> _1",),
        "Resto": ("_0 % _1",), "RestoConSigno": ("int(math.fmod(_0, _1))",),
        "RestoPaso": ("_0 - int(_0 / _1) * _1",), "RestoDecimal": ("math.fmod(_0, _1)",),
        "Recurso": ("contextlib.nullcontext(_0)",), "Cerrable": ("contextlib.closing(_0)",),
    },
    "String": {
        "charAt": ("_0[_1]",), "substring": ("_0[_1:]", "_0[_1:_2]"),
        "toUpperCase": ("_0.upper()",), "toLowerCase": ("_0.lower()",),
        "trim": ("_0.strip()",), "isEmpty": ("_0 == ''",), "contains": ("_1 in _0",),
        "startsWith": ("_0.startswith(_1)",), "endsWith": ("_0.endswith(_1)",),
        "indexOf": ("_0.find(_1)", "_0.find(_1, _2)"), "lastIndexOf": ("_0.rfind(_1)",),
        "equalsIgnoreCase": ("_0.lower() == _1.lower()",),
        "compareTo": ("(_0 > _1) - (_0 < _1)",), "concat": ("_0 + _1",),
        "replace": ("_0.replace(_1, _2)",), "toCharArray": ("list(_0)",),
        "split": ("re.split(_1, _0)",), "length": ("len(_0)",),
    },
    "Integer": {
        "parseInt": ("int(_0)", "int(_0, _1)"), "valueOf": ("int(_0)", "int(_0, _1)"),
        "MAX": ("2147483647",), "MIN": ("-2147483648",),
    },
    "Long": {
        "parseLong": ("int(_0)", "int(_0, _1)"), "valueOf": ("int(_0)", "int(_0, _1)"),
        "MAX": ("9223372036854775807",), "MIN": ("-9223372036854775808",),
    },
    "Double": {"parseDouble": ("float(_0)",), "valueOf": ("float(_0)",)},
    "Float": {"parseFloat": ("float(_0)",), "valueOf": ("float(_0)",)},
    "Boolean": {"parseBoolean": ("_0.lower() == 'true'",),
                "valueOf": ("str(_0).lower() == 'true'",)},
    "Math": {
        "abs": ("abs(_0)",), "max": ("max(_0, _1)",), "min": ("min(_0, _1)",),
        "sqrt": ("math.sqrt(_0)",), "pow": ("math.pow(_0, _1)",),
        "floor": ("float(math.floor(_0))",), "ceil": ("float(math.ceil(_0))",),
        "round": ("math.floor(_0 + 0.5)",), "random": ("random.random()",),
        "PI": ("math.pi",), "E": ("math.e",),
    },
    "File": {
        "nuevo": ("pathlib.Path(_0)", "pathlib.Path(_0, _1)"),
        "exists": ("_0.exists()",), "isFile": ("_0.is_file()",),
        "isDirectory": ("_0.is_dir()",), "getName": ("_0.name",), "getPath": ("str(_0)",),
        "getAbsolutePath": ("str(_0.absolute())",),
        "length": ("_0.stat().st_size if _0.is_file() else 0",),
        "createNewFile": ("not _0.exists() and _0.touch() is None",),
        "mkdir": ("_0.parent.is_dir() and not _0.exists() and _0.mkdir() is None",),
        "mkdirs": ("not _0.exists() and _0.mkdir(parents=True) is None",),
        "delete": ("_0.exists() and (_0.rmdir() if _0.is_dir() else _0.unlink()) is None",),
        "listFiles": ("sorted(_0.iterdir()) if _0.is_dir() else None",),
    },
    "Escritor": _ESCRITOR,
    "Lector": {
        "readLine": ("next((linea.rstrip('\\n') for linea in _0), None)",),
        "read": ("next(map(ord, _0.read(1)), -1)",),
    },
    "Abrir": {
        "Lectura": ("open(_0, encoding='utf-8')",),
        "Escritura": ("open(_0, 'w', encoding='utf-8')",
                      "open(_0, 'a' if _1 else 'w', encoding='utf-8')"),
        "LecturaBinaria": ("open(_0, 'rb')",),
        "EscrituraBinaria": ("open(_0, 'wb')", "open(_0, 'ab' if _1 else 'wb')"),
    },
    "Objetos": {"escribir": ("pickle.dump(_1, _0)",), "leer": ("pickle.load(_0)",)},
    "EscanerLineas": {
        **_escaner("{}.splitlines()", "_0.pop(0)", "''.join(_0[:1])"),
        "siguienteLinea": ("_0.pop(0)",), "hasNext": ("any(map(str.strip, _0))",),
    },
    "EscanerPalabras": {
        **_escaner("{}.split()", "_0.pop(0)", "''.join(_0[:1])"),
        "hasNext": ("len(_0) > 0",),
    },
    "EscanerMixto": {
        **_escaner(r"re.findall(r'\n|[^\S\n]+|\S+', {})", _PALABRA_MIXTA, _SIGUIENTE_MIXTA),
        "siguienteLinea": ("''.join(iter(lambda: _0.pop(0) if _0 else '\\n', '\\n'))",),
        "hasNext": ("any(map(str.strip, _0))",),
    },
    "Teclado": {
        "nuevo": ("sys.stdin",), "nextLine": ("input()",), "next": ("input().split()[0]",),
        **dict.fromkeys(("nextInt", "nextLong", "nextShort", "nextByte"), ("int(input())",)),
        **dict.fromkeys(("nextFloat", "nextDouble"), ("float(input())",)),
        "nextBoolean": ("input().strip().lower() == 'true'",),
    },
    "Salida": {"print": ("print(_0, end='')",)},
    "Error": {
        "print": ("print(_0, end='', file=sys.stderr)",),
        "println": ("print(file=sys.stderr)", "print(_0, file=sys.stderr)"),
    },
}
_PLANTILLAS = {f"nativo{familia}{operacion}": plantillas
               for familia, operaciones in _FAMILIAS.items()
               for operacion, plantillas in operaciones.items()}

_ACUMULAN = {"nativoAcumular", "nativoRealAcumulado", "nativoCociente", "nativoResto"}

# cuando no se usa el resultado basta con la acción
_COMO_SENTENCIA = {
    "nativoFilecreateNewFile": "_0.touch()",
    "nativoFilemkdir": "_0.mkdir(exist_ok=True)",
    "nativoFilemkdirs": "_0.mkdir(parents=True, exist_ok=True)",
    "nativoFiledelete": "_0.rmdir() if _0.is_dir() else _0.unlink(missing_ok=True)",
}


_CON_FORMATO = {"Stringformat", "Escritorprintf"}


def existe(familia: str, operacion: str) -> bool:
    return operacion in _FAMILIAS.get(familia, ()) or familia + operacion in _CON_FORMATO


class _Sustituir(ast.NodeTransformer):
    def __init__(self, operandos: List[ast.expr]):
        self.operandos = operandos

    def visit_Name(self, nodo):
        if nodo.id[0] == "_" and nodo.id[1:].isdigit():
            return copy.deepcopy(self.operandos[int(nodo.id[1:])])
        return nodo


def _aplicar(plantilla: str, operandos: List[ast.expr]) -> ast.expr:
    return _Sustituir(operandos).visit(ast.parse(plantilla, mode="eval").body)


class _Literal(int):
    """Un entero que se escribe como en el programa (0x1A, 0b1010)."""
    escrito = ""

    def __repr__(self):
        return self.escrito


def _constante(nodo: ast.expr):
    """El valor de un entero escrito tal cual (también negativo), o None."""
    if isinstance(nodo, ast.UnaryOp) and isinstance(nodo.op, ast.USub):
        valor = _constante(nodo.operand)
        return None if valor is None else -valor
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, int) \
            and not isinstance(nodo.value, bool):
        return int(nodo.value)
    return None


def _simplificar(nodo: ast.expr) -> ast.expr:
    """``9 + 1`` → ``10`` y ``n - 1 + 1`` → ``n``, en los límites de un range."""
    if not isinstance(nodo, ast.BinOp) or not isinstance(nodo.op, (ast.Add, ast.Sub)):
        return nodo
    valor = _constante(nodo.right)
    if valor is None:
        return nodo
    signo = 1 if isinstance(nodo.op, ast.Add) else -1
    base, total = nodo.left, signo * valor
    if isinstance(base, ast.BinOp) and isinstance(base.op, (ast.Add, ast.Sub)) \
            and _constante(base.right) is not None:
        total += _constante(base.right) * (1 if isinstance(base.op, ast.Add) else -1)
        base = base.left
    if _constante(base) is not None:
        return ast.parse(str(_constante(base) + total), mode="eval").body
    if total == 0:
        return base
    return ast.BinOp(base, ast.Add() if total > 0 else ast.Sub(), ast.Constant(abs(total)))


def _rango(operandos: List[ast.expr]) -> ast.expr:
    inicio, fin, paso = operandos[0], _simplificar(operandos[1]), operandos[2]
    if _constante(paso) != 1:
        argumentos = [inicio, fin, paso]
    else:
        argumentos = [fin] if _constante(inicio) == 0 else [inicio, fin]
    return ast.Call(ast.Name("range", ast.Load()), argumentos, [])


def _con_formato(operandos: List[ast.expr]) -> ast.expr:
    """``printf``: los formatos de Java y Python coinciden salvo ``%n``."""
    formato, valores = operandos[0], operandos[1:]
    if isinstance(formato, ast.Constant) and isinstance(formato.value, str):
        formato = ast.Constant(formato.value.replace("%n", "\n"))
    else:
        formato = _aplicar("_0.replace('%n', '\\n')", [formato])
    derecha = ast.Tuple(valores, ast.Load())
    return ast.BinOp(formato, ast.Mod(), derecha)


class _Nativo(ast.NodeTransformer):
    def __init__(self, propias: Iterable[str]):
        self.propias = set(propias)           # clases del programa: mandan sobre las de Java

    def visit_Call(self, nodo):
        self.generic_visit(nodo)
        funcion = nodo.func
        if isinstance(funcion, ast.Attribute) and funcion.attr == "toString" and not nodo.args:
            if isinstance(funcion.value, ast.Call) and ast.unparse(funcion.value) == "super()":
                funcion.attr = "__str__"
                return nodo
            return _aplicar("str(_0)", [funcion.value])
        if not isinstance(funcion, ast.Name) or not funcion.id.startswith("nativo"):
            return nodo
        operandos = nodo.args
        if funcion.id == "nativoRango":
            return _rango(operandos)
        if funcion.id == "nativoRangoCaracteres":
            return _aplicar("map(chr, _0)", [_rango(operandos)])
        if funcion.id == "nativoStringformat":
            return _con_formato(operandos)
        if funcion.id == "nativoSalidaprintf":
            return _aplicar("print(_0, end='')", [_con_formato(operandos)])
        if funcion.id == "nativoErrorprintf":
            return _aplicar("print(_0, end='', file=sys.stderr)", [_con_formato(operandos)])
        if funcion.id == "nativoEscritorprintf":
            return _aplicar("_0.write(_1)", [operandos[0], _con_formato(operandos[1:])])
        plantillas = _PLANTILLAS.get(funcion.id)
        if plantillas is None:
            return nodo
        minimo = _operandos(plantillas[0])
        return _aplicar(plantillas[max(0, min(len(operandos) - minimo, len(plantillas) - 1))],
                        operandos)

    def visit_Expr(self, nodo):
        llamada = nodo.value
        if isinstance(llamada, ast.Call) and isinstance(llamada.func, ast.Name) \
                and llamada.func.id in _COMO_SENTENCIA:
            operandos = [self.visit(a) for a in llamada.args]
            return ast.Expr(_aplicar(_COMO_SENTENCIA[llamada.func.id], operandos))
        return self.generic_visit(nodo)

    def visit_Assign(self, nodo):
        """``x = x // 10`` (de ``x /= 10``) → ``x //= 10``"""
        marca = nodo.value.func if isinstance(nodo.value, ast.Call) else None
        acumula = isinstance(marca, ast.Name) and marca.id in _ACUMULAN
        self.generic_visit(nodo)
        valor = nodo.value
        if acumula and len(nodo.targets) == 1 and isinstance(valor, ast.BinOp) \
                and ast.unparse(nodo.targets[0]) == ast.unparse(valor.left):
            return ast.AugAssign(nodo.targets[0], valor.op, valor.right)
        return nodo

    def visit_IfExp(self, nodo):
        """``'a' if True else 'w'`` → ``'a'``"""
        self.generic_visit(nodo)
        if isinstance(nodo.test, ast.Constant) and isinstance(nodo.test.value, bool):
            return nodo.body if nodo.test.value else nodo.orelse
        return nodo

    def visit_Compare(self, nodo):
        """``x == None`` → ``x is None``"""
        self.generic_visit(nodo)
        derecha = nodo.comparators[0]
        if len(nodo.ops) == 1 and isinstance(derecha, ast.Constant) and derecha.value is None:
            nodo.ops = [{ast.Eq: ast.Is, ast.NotEq: ast.IsNot}[type(nodo.ops[0])]()]
        return nodo

    def visit_UnaryOp(self, nodo):
        """``not not listo`` → ``listo`` (en Java el operando siempre es boolean)"""
        self.generic_visit(nodo)
        dentro = nodo.operand
        if isinstance(nodo.op, ast.Not) and isinstance(dentro, ast.UnaryOp) \
                and isinstance(dentro.op, ast.Not):
            return dentro.operand
        return nodo

    def visit_Name(self, nodo):
        if nodo.id in EXCEPCIONES and nodo.id not in self.propias:
            nodo.id = EXCEPCIONES[nodo.id]
        return nodo

    def visit_FunctionDef(self, nodo):
        self.generic_visit(nodo)
        parametros = [a.arg for a in nodo.args.args]
        if nodo.name == "toString" and parametros == ["self"]:
            nodo.name = "__str__"
        elif nodo.name == "equals" and len(parametros) == 2 and parametros[0] == "self":
            nodo.name = "__eq__"
        return nodo


def _operandos(plantilla: str) -> int:
    return len({n.id for n in ast.walk(ast.parse(plantilla, mode="eval"))
                if isinstance(n, ast.Name) and n.id[0] == "_" and n.id[1:].isdigit()})


def _ampliar_capturas(arbol: ast.AST) -> None:
    """Lo que en Java es una IOException al leer objetos, ``pickle`` lo separa."""
    if not any(isinstance(n, ast.Attribute) and ast.unparse(n) == "pickle.load"
               for n in ast.walk(arbol)):
        return
    extra = {"OSError": ["EOFError", "pickle.UnpicklingError"],
             "ImportError": ["AttributeError"]}
    for captura in ast.walk(arbol):
        if isinstance(captura, ast.ExceptHandler) and captura.type is not None:
            tipos = captura.type.elts if isinstance(captura.type, ast.Tuple) else [captura.type]
            nombres = [ast.unparse(t) for t in tipos]
            completos = list(dict.fromkeys(
                n for nombre in nombres for n in [nombre, *extra.get(nombre, [])]))
            if completos != nombres:
                captura.type = ast.parse(f"({', '.join(completos)})", mode="eval").body


def _renombrar_locales(arbol: ast.AST) -> None:
    """Una variable de Java llamada ``input`` o ``max`` taparía la función de
    Python: pasa a ser ``input_``. En Java una variable no se puede llamar, así
    que ``input(…)`` siempre es la función."""
    reservados = set(dir(builtins)) | set(MODULOS)
    for funcion in ast.walk(arbol):
        if not isinstance(funcion, ast.FunctionDef):
            continue
        nodos = list(ast.walk(funcion))
        locales = {n.arg for n in nodos if isinstance(n, ast.arg)}
        locales |= {n.id for n in nodos
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        locales |= {n.name for n in nodos if isinstance(n, ast.ExceptHandler)}
        cambian = locales & reservados
        llamadas = {id(n.func) for n in nodos if isinstance(n, ast.Call)}
        for n in nodos:
            if isinstance(n, ast.Name) and n.id in cambian and id(n) not in llamadas:
                n.id += "_"
            elif isinstance(n, ast.arg) and n.arg in cambian:
                n.arg += "_"
            elif isinstance(n, ast.ExceptHandler) and n.name in cambian:
                n.name += "_"


def _quitar_pass(arbol: ast.AST) -> None:
    """El ``;`` suelto de Java solo hace falta en un bloque vacío."""
    for nodo in ast.walk(arbol):
        for campo in ("body", "orelse", "finalbody"):
            sentencias = getattr(nodo, campo, None)
            if isinstance(sentencias, list) and len(sentencias) > 1:
                quedan = [s for s in sentencias if not isinstance(s, ast.Pass)]
                setattr(nodo, campo, quedan or sentencias[:1])


def _quitar_escaneres(arbol: ast.AST) -> None:
    """``sc = sys.stdin`` sobra si todo se lee con ``input()``."""
    for funcion in ast.walk(arbol):
        if not isinstance(funcion, ast.FunctionDef):
            continue
        usados = {n.id for n in ast.walk(funcion)
                  if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        for nodo in ast.walk(funcion):
            for campo in ("body", "orelse", "finalbody"):
                sentencias = getattr(nodo, campo, None)
                if not isinstance(sentencias, list):
                    continue
                quedan = [s for s in sentencias if not (
                    isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name)
                    and s.targets[0].id not in usados and ast.unparse(s.value) == "sys.stdin")]
                if len(quedan) != len(sentencias):
                    setattr(nodo, campo, quedan or [ast.Pass()])


def a_nativo(python: str, propias: Iterable[str] = ()) -> Tuple[str, List[str]]:
    """(código final, módulos estándar que necesita). Lanza ``SyntaxError`` si lo
    que generó el motor no es Python válido."""
    arbol = ast.parse(python)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Constant) and type(nodo.value) is int:
            literal = _Literal(nodo.value)
            literal.escrito = ast.get_source_segment(python, nodo) or str(nodo.value)
            nodo.value = literal
    _renombrar_locales(arbol)
    arbol = _Nativo(propias).visit(arbol)
    _ampliar_capturas(arbol)
    _quitar_escaneres(arbol)
    _quitar_pass(arbol)
    ast.fix_missing_locations(arbol)
    codigo = ast.unparse(arbol)
    compile(codigo, "<traducción>", "exec", dont_inherit=True)
    usados = {n.value.id for n in ast.walk(arbol)
              if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    return codigo, [m for m in MODULOS if m in usados]
