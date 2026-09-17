from typing import Optional

if __package__:
    from ..modelo.error_lexico import ErrorLexico
    from ..modelo.simbolos import Simbolos
    from ..modelo.token import Token
    from ..tablas.tabla_palabras_reservadas import TablaPalabrasReservadas
else:
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from anaLEX.modelo.error_lexico import ErrorLexico
    from anaLEX.modelo.simbolos import Simbolos
    from anaLEX.modelo.token import Token
    from anaLEX.tablas.tabla_palabras_reservadas import TablaPalabrasReservadas

class EspecificacionAFD:
    LETRAS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_$"
    DIGITOS = "0123456789"

    def __init__(self):
        self.estados_aceptacion = {
            1: "IDENTIFICADOR",
        }
        self.transiciones = {
            0: {"letra": 1},
            1: {"letra": 1, "digito": 1},
        }

    def obtener_tipo_caracter(self, c: str) -> str:
        if c in self.LETRAS:  return "letra"
        if c in self.DIGITOS: return "digito"
        return "desconocido"

    def categoria_valida(self, estado: int, c: str) -> Optional[str]:
        posibles = self.transiciones.get(estado, {})
        tipo_c = self.obtener_tipo_caracter(c)
        return tipo_c if tipo_c in posibles else None


class AFDNumeros:
    HEXDIGITOS = "0123456789abcdefABCDEF"
    DIGITOS    = "0123456789"
    OCTALES    = "01234567"
    BINARIOS   = "01"

    # "cero" antes que "digito" para que "0" no se confunda con dígito genérico
    PRIORIDAD = ["cero", "hexdigito", "octal", "bin", "digito",
                 "x", "b", ".", "e", "p", "signo", "l", "f", "d", "_"]

    def __init__(self):
        self.estados_aceptacion = {
            1:  "nint",     # "0"
            2:  "nint",     # 123, 1_000
            5:  "nint",     # 0x1F
            8:  "nint",     # 0b101
            10: "nint",     # 017
            12: "ndouble",  # "5."
            13: "ndouble",  # "5.3"
            17: "ndouble",  # "5e10"
            24: "ndouble",  # "0x1.8p3"
            27: "ndouble",  # ".5"
            29: "nlong",    # sufijo L
            30: "nfloat",   # sufijo F
            31: "ndouble",  # sufijo D
        }

        self.transiciones = {
            0:  {"cero": 1, "digito": 2, ".": 26},

            # "0" y sus ramas (hex/bin/octal/decimal)
              1:  {"x": 4, "b": 7, "octal": 10, "_": 11,
                  ".": 12, "e": 15, "l": 29, "f": 30, "d": 31},

            # Decimal (empieza con 1-9)
              2:  {"digito": 2, "_": 3,
                  ".": 12, "e": 15, "l": 29, "f": 30, "d": 31},
            3: {"digito": 2},

            # Hexadecimal: 0x...
            4:  {"hexdigito": 5},
            5:  {"hexdigito": 5, "_": 6, ".": 19, "p": 22, "l": 29},
            6: {"hexdigito": 5},

            # Binario: 0b...
            7:  {"bin": 8},
            8:  {"bin": 8, "_": 9, "l": 29},
            9: {"bin": 8},

            # Octal: 0 seguido de 0-7
            10: {"octal": 10, "_": 11, "l": 29},
            11: {"octal": 10},

            # Punto decimal: "digitos." / "digitos.digitos"
            12: {"digito": 13, "e": 15, "f": 30, "d": 31},
            13: {"digito": 13, "_": 14, "e": 15, "f": 30, "d": 31},
            14: {"digito": 13},

            # Exponente decimal: (e|E)(+|-)?digitos
            15: {"signo": 16, "digito": 17},
            16: {"digito": 17},
            17: {"digito": 17, "_": 18, "f": 30, "d": 31},
            18: {"digito": 17},

            # Hexfloat: 0x hexdigitos ('.' hexdigitos?)? (p|P) exponente
            19: {"hexdigito": 20, "p": 22},
            20: {"hexdigito": 20, "_": 21, "p": 22},
            21: {"hexdigito": 20},
            22: {"signo": 23, "digito": 24},
            23: {"digito": 24},
            24: {"digito": 24, "_": 25, "f": 30, "d": 31},
            25: {"digito": 24},

            # Punto inicial: ".5"
            26: {"digito": 27},
            27: {"digito": 27, "_": 28, "e": 15, "f": 30, "d": 31},
            28: {"digito": 27},

            # Sufijos: estados terminales
            29: {}, 30: {}, 31: {},
        }

    def coincide(self, categoria: str, c: str) -> bool:
        if categoria == "cero":       return c == "0"
        if categoria == "digito":     return c in self.DIGITOS
        if categoria == "hexdigito":  return c in self.HEXDIGITOS
        if categoria == "octal":      return c in self.OCTALES
        if categoria == "bin":        return c in self.BINARIOS
        if categoria == "x":          return c in "xX"
        if categoria == "b":          return c in "bB"
        if categoria == ".":          return c == "."
        if categoria == "e":          return c in "eE"
        if categoria == "p":          return c in "pP"
        if categoria == "signo":      return c in "+-"
        if categoria == "l":          return c in "lL"
        if categoria == "f":          return c in "fF"
        if categoria == "d":          return c in "dD"
        if categoria == "_":          return c == "_"
        return False

    def categoria_valida(self, estado: int, c: str) -> Optional[str]:
        posibles = self.transiciones.get(estado, {})
        for categoria in self.PRIORIDAD:
            if categoria in posibles and self.coincide(categoria, c):
                return categoria
        return None

class AFDOperadores:
    def __init__(self):

        self.estados_aceptacion = {
            # Aritméticos
            1: "+",   2: "++",  3: "+=",
            4: "-",   5: "--",  6: "-=",  7: "->",
            8: "*",   9: "*=",
            10: "/",  11: "/=",
            12: "%",  13: "%=",

            # Asignación / relacional "="
            14: "=",   15: "==",

            # Relacionales y bits "<" ">"
            16: "<",   17: "<=",  18: "<<",  19: "<<=",
            20: ">",   21: ">=",  22: ">>",  23: ">>=",  24: ">>>", 25: ">>>=",

            # Lógico / relacional "!"
            26: "!",   27: "!=",

            # Lógico / bits "&"
            28: "&",   29: "&&",  30: "&=",

            # Lógico / bits "|"
            31: "|",   32: "||",  33: "|=",

            # Bits "^"
            34: "^",   35: "^=",

            # Bits "~"
            36: "~",

            # Otros: ":" "::"
            37: ":",   38: "::",

            # Otros: "?"
            39: "?",

            # Otros: "." "..."
            40: ".",   42: "...",

            # Delimitadores
            43: "(", 44: ")", 45: "{", 46: "}",
            47: "[", 48: "]", 49: ";", 50: ",", 51: "@",
        }

        self.transiciones = {
            0: {
                "+": 1, "-": 4, "*": 8, "/": 10, "%": 12,
                "=": 14, "<": 16, ">": 20, "!": 26,
                "&": 28, "|": 31, "^": 34, "~": 36,
                ":": 37, "?": 39, ".": 40,
                "(": 43, ")": 44, "{": 45, "}": 46,
                "[": 47, "]": 48, ";": 49, ",": 50, "@": 51,
            },

            # "+"
            1: {"+": 2, "=": 3}, 2: {}, 3: {},

            # "-"
            4: {"-": 5, "=": 6, ">": 7}, 5: {}, 6: {}, 7: {},

            # "*"
            8: {"=": 9}, 9: {},

            # "/"
            10: {"=": 11}, 11: {},

            # "%"
            12: {"=": 13}, 13: {},

            # "="
            14: {"=": 15}, 15: {},

            # "<"
            16: {"=": 17, "<": 18}, 17: {},
            18: {"=": 19}, 19: {},

            # ">"
            20: {"=": 21, ">": 22}, 21: {},
            22: {"=": 23, ">": 24}, 23: {},
            24: {"=": 25}, 25: {},

            # "!"
            26: {"=": 27}, 27: {},

            # "&"
            28: {"&": 29, "=": 30}, 29: {}, 30: {},

            # "|"
            31: {"|": 32, "=": 33}, 32: {}, 33: {},

            # "^"
            34: {"=": 35}, 35: {},

            # "~"
            36: {},

            # ":"
            37: {":": 38}, 38: {},

            # "?"
            39: {},

            # "." / "..."
            40: {".": 41},
            41: {".": 42},
            42: {},

            # Delimitadores
            43: {}, 44: {}, 45: {}, 46: {},
            47: {}, 48: {}, 49: {}, 50: {}, 51: {},
        }

    def categoria_valida(self, estado: int, c: str) -> Optional[str]:
        posibles = self.transiciones.get(estado, {})
        return c if c in posibles else None
