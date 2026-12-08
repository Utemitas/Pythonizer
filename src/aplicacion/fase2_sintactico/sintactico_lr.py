"""Analizador sintáctico LR de un programa con una gramática dada."""

from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from aplicacion.fase2_sintactico import gramaticas
from dominio.fase1_lexico.afd.lexer import Lexer
from dominio.fase1_lexico.modelo.error_lexico import ErrorLexico
from dominio.fase1_lexico.modelo.token import Token
from dominio.fase2_sintactico.analizador_lr.ana_sin_lr import AnaSinLR


@dataclass
class ResultadoLR:
    tokens: List[Token]
    analizador: AnaSinLR
    errores_lexicos: List[ErrorLexico]
    errores_sintacticos: List[Tuple[int, int, str]] = field(default_factory=list)
    token_error: Optional[Token] = None         # donde se detuvo el análisis
    aceptada: bool = False                      # sin errores léxicos ni sintácticos


def token_del_error(analizador: AnaSinLR) -> Optional[Token]:
    """Token donde se detuvo el análisis LR: el último registro de la traza dice
    cuánta entrada faltaba. Si era el "$", se usa el último token real."""
    if not analizador.hist_entrada:
        return None
    tira = analizador.tiraTokens
    total = len(tira) if tira and tira[-1] == "$" else len(tira) + 1
    indice = total - len(analizador.hist_entrada[-1])
    reales = [token for token in tira[:indice + 1] if token != "$"]
    return reales[-1] if reales else None


def correr(codigo: str, crear_analizador: Callable[[List[Token]], AnaSinLR]) -> ResultadoLR:
    """Un error sintáctico no es un fallo: la traza queda registrada hasta ahí."""
    lexer = Lexer()
    tokens = lexer.lexerFuente(codigo)
    analizador = crear_analizador(tokens)
    resultado = ResultadoLR(tokens, analizador, lexer.tablaErrores)
    try:
        resultado.aceptada = analizador.analizar(mostrar=False) and not lexer.tablaErrores
    except SyntaxError as error:
        token = resultado.token_error = token_del_error(analizador)
        linea, columna = (token.linea, token.columna) if token else (0, 0)
        resultado.errores_sintacticos.append((linea, columna, str(error)))
    return resultado


def ejecutar(texto_gramatica: str, codigo: str) -> ResultadoLR:
    gramatica = gramaticas.cargar_aumentada(texto_gramatica, "El análisis sintáctico LR")
    return correr(codigo, lambda tokens: AnaSinLR(tokens, gramatica))
