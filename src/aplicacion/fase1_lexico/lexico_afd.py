"""Analizador léxico propio (AFD)."""

from dominio.fase1_lexico.afd.lexer import Lexer


def ejecutar(codigo: str) -> dict:
    """``{"tokens", "simbolos", "errores"}`` del programa."""
    lexer = Lexer()
    lexer.lexerFuente(codigo)
    return lexer.reporte()
