"""
Pruebas de AnaSemLR (análisis sintáctico-semántico LR con evaluación
diferida) sobre los programas de tests/Analizador_Semantico.

Ejecutar desde la raíz del repositorio:
    python3 -m unittest discover -s tests/Unitarias -v
"""

import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from anaLEX.motor.lexer import Lexer  # noqa: E402
from anaSINanaSEM.gramatica import Gramatica  # noqa: E402
from anaSINanaSEM.anaSinLR import AnaSinLR  # noqa: E402
from anaSINanaSEM.anaSem import AnaSemLR, NodoSemantico, TablaAcciones  # noqa: E402

CARPETA = RAIZ / "tests" / "Analizador_Semantico"


def preparar(numero, acciones=None):
    gramatica = Gramatica()
    gramatica.cargar_desde_txt(str(CARPETA / f"G{numero}.txt"))
    tabla = TablaAcciones(gramatica)
    if acciones is None:
        tabla.cargar_desde_txt(str(CARPETA / f"AccionesG{numero}.txt"))
    else:
        tabla.cargar_desde_texto(acciones)
    return gramatica, tabla


def analizar(numero, fuente, acciones=None):
    gramatica, tabla = preparar(numero, acciones)
    analizador = AnaSemLR(Lexer().lexerFuente(fuente), gramatica, tabla)
    analizador.analizar(mostrar=False)
    return analizador


def programa(nombre):
    return (CARPETA / f"{nombre}.txt").read_text(encoding="utf-8")


class TestProgramasDePrueba(unittest.TestCase):
    ESPERADO = {
        ("P1G1", 1): "(a)+b",
        ("P2G1", 1): "a*b+c",
        ("P1G2", 2): "edad = 0\npromedio = 0.0\n",
        ("P2G2", 2): "a = 0\nb = 0\nc = 0\nd = 0\n",
        ("P1G3", 3): "matriz = [[0 for _ in range(5)] for _ in range(5)]",
        ("P2G3", 3): "a = 0",
    }

    def test_traducciones(self):
        for (nombre, numero), esperado in self.ESPERADO.items():
            with self.subTest(nombre):
                analizador = analizar(numero, programa(nombre))
                self.assertEqual(analizador.traduccion, esperado)
                self.assertEqual(analizador.errores_semanticos, [])

    def test_historial_paralelo(self):
        analizador = analizar(1, programa("P2G1"))
        self.assertEqual(len(analizador.hist_semantica), len(analizador.hist_salida))
        # los desplazamientos no ejecutan acciones
        for salida, semantica in zip(analizador.hist_salida, analizador.hist_semantica):
            if salida.startswith("d"):
                self.assertEqual(semantica, [])
        self.assertEqual(analizador.hist_semantica[-1], ['Traducción: "a*b+c"'])


class TestOtrasEntradas(unittest.TestCase):
    def test_char_y_float(self):
        self.assertEqual(analizar(3, "char c[2];").traduccion, "c = ['' for _ in range(2)]")
        self.assertEqual(analizar(3, "float x;").traduccion, "x = 0.0")

    def test_expresion_con_parentesis(self):
        self.assertEqual(analizar(1, "(a+b)*c").traduccion, "(a+b)*c")

    def test_varias_declaraciones_con_listas(self):
        traduccion = analizar(2, "int a, b; float c;").traduccion
        self.assertEqual(traduccion, "a = 0\nb = 0\nc = 0.0\n")


class TestEvaluacionDiferida(unittest.TestCase):
    def test_heredado_queda_pendiente_y_luego_se_resuelve(self):
        analizador = analizar(2, "int a, b;")
        lineas = [linea for paso in analizador.hist_semantica for linea in paso]
        self.assertIn("{L1.tipo = L0.tipo}  ⇒  pendiente (falta L0.tipo)", lineas)
        self.assertIn('   ↳ L⟨, b⟩.trad = "b = 0\\n"', lineas)
        # el pendiente se resuelve en la reducción de D -> T id L ;
        indice = analizador.hist_salida.index("r2: D -> T id L ;")
        self.assertIn("{L.tipo = T.val}  ⇒  L.tipo = 0", analizador.hist_semantica[indice])

    def test_tipo_heredado_llega_a_todas_las_L(self):
        raiz = analizar(2, "float a, b, c;").raiz
        tipos = [nodo.valor("tipo") for nodo in raiz.recorrer() if nodo.simbolo == "L"]
        self.assertEqual(tipos, [0.0, 0.0, 0.0])

    def test_heredado_sin_definir_es_error_semantico(self):
        # sin {L.tipo = T.val} nadie le da valor a L.tipo
        acciones = programa("AccionesG2").replace("{L.tipo = T.val }\n", "")
        self.assertNotIn("L.tipo = T.val", acciones)
        analizador = analizar(2, "int a, b;", acciones)
        self.assertIsNone(analizador.traduccion)
        self.assertTrue(analizador.errores_semanticos)
        self.assertTrue(any("ninguna acción define L.tipo" in error
                            for error in analizador.errores_semanticos))

    def test_atributo_definido_dos_veces(self):
        acciones = "T → int\n{T.val = 0}\n{T.val = 1}"
        analizador = analizar(3, "int a;", acciones)
        self.assertTrue(any("se definió dos veces" in error
                            for error in analizador.errores_semanticos))


class TestArbol(unittest.TestCase):
    def test_arbol_anotado(self):
        raiz = analizar(3, "int v[3];").raiz
        self.assertIsInstance(raiz, NodoSemantico)
        self.assertEqual(raiz.simbolo, "S")
        self.assertEqual([hijo.simbolo for hijo in raiz.hijos], ["T", "V", ";"])
        hojas = [nodo.valor("lexema") for nodo in raiz.recorrer() if nodo.es_hoja]
        self.assertEqual(hojas, ["int", "v", "[", "3", "]", ";"])
        self.assertIn('V’ [val="[0 for _ in range(3)]", base=0]', raiz.a_texto())

    def test_padres(self):
        raiz = analizar(1, "a+b").raiz
        for nodo in raiz.recorrer():
            for hijo in nodo.hijos:
                self.assertIs(hijo.padre, nodo)


class TestErrorSintactico(unittest.TestCase):
    def test_se_propaga_como_en_ana_sin_lr(self):
        gramatica, tabla = preparar(1)
        analizador = AnaSemLR(Lexer().lexerFuente("a+"), gramatica, tabla)
        with self.assertRaises(SyntaxError):
            analizador.analizar(mostrar=False)
        self.assertEqual(len(analizador.hist_semantica), len(analizador.hist_salida))


class TestAnaSinLRSinCambios(unittest.TestCase):
    def test_pila_de_valores_guarda_tokens(self):
        gramatica, _ = preparar(1)
        analizador = AnaSinLR(Lexer().lexerFuente("a+b"), gramatica)
        self.assertTrue(analizador.analizar(mostrar=False))
        self.assertEqual(analizador.pila_valores, [None])


if __name__ == "__main__":
    unittest.main()
