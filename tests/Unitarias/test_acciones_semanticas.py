"""
Pruebas de TablaAcciones y ExpresionSemantica sobre las tres gramáticas de
tests/Analizador_Semantico (G1 expresiones, G2 declaraciones, G3 arreglos).

Ejecutar desde la raíz del repositorio:
    python3 -m unittest discover -s tests/Unitarias -v
"""

import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from anaSINanaSEM.gramatica import Gramatica  # noqa: E402
from anaSINanaSEM.anaSem import (  # noqa: E402
    AccionSemantica, Caracter, ErrorAccionSemantica, ParserAccion, TablaAcciones,
)

CARPETA = RAIZ / "tests" / "Analizador_Semantico"


def cargar(numero):
    gramatica = Gramatica()
    gramatica.cargar_desde_txt(str(CARPETA / f"G{numero}.txt"))
    tabla = TablaAcciones(gramatica).cargar_desde_txt(str(CARPETA / f"AccionesG{numero}.txt"))
    return gramatica, tabla


def evaluar(accion, valores):
    """Ejecuta la acción tomando los valores de un dict {'E1.trad': ...}."""
    return accion.ejecutar(lambda ref: valores[str(ref)])


def posiciones(accion):
    return [(str(ref), ref.posicion) for ref in [accion.destino] + accion.dependencias()]


class TestExpresion(unittest.TestCase):
    def test_literales(self):
        _, expr = ParserAccion('X.a = "a\\nb"').parsear()
        self.assertEqual(expr.evaluar(None), "a\nb")
        _, expr = ParserAccion("X.a = 0").parsear()
        self.assertEqual(expr.evaluar(None), 0)
        _, expr = ParserAccion("X.a = 0.0").parsear()
        self.assertIsInstance(expr.evaluar(None), float)
        _, expr = ParserAccion("X.a = ''").parsear()
        self.assertIsInstance(expr.evaluar(None), Caracter)

    def test_concatenacion_convierte_valores(self):
        _, expr = ParserAccion('X.a = "x = " + Y.v + ", " + Z.v + ", " + W.v').parsear()
        valores = {"Y.v": 0, "Z.v": 0.0, "W.v": Caracter("")}
        self.assertEqual(expr.evaluar(lambda r: valores[str(r)]), "x = 0, 0.0, ''")

    def test_apostrofo_tipografico(self):
        destino, _ = ParserAccion("{V1’.base = V’.base}"[1:-1]).parsear()
        self.assertEqual(destino.nombre, "V1'")

    def test_falta_mas(self):
        with self.assertRaisesRegex(ErrorAccionSemantica, "falta un '\\+'"):
            ParserAccion('T0.trad = T1.trad + "*" F.trad').parsear()

    def test_errores_de_sintaxis(self):
        for texto in ['X.a = "sin cerrar', "X.a =", "X = 1", "X.a 1", "X.a = Y"]:
            with self.subTest(texto=texto), self.assertRaises(ErrorAccionSemantica):
                ParserAccion(texto).parsear()


class TestResolucion(unittest.TestCase):
    def test_numeracion(self):
        accion = AccionSemantica.desde_texto(
            "D0.trad = D1.trad + D2.trad", "D", ["D", "D"])
        self.assertEqual(posiciones(accion), [("D0.trad", 0), ("D1.trad", 1), ("D2.trad", 2)])

    def test_sin_numero_y_repetido_es_el_izquierdo(self):
        accion = AccionSemantica.desde_texto("V'.val = V1'.val", "V'", ["[", "nint", "]", "V'"])
        self.assertEqual(posiciones(accion), [("V'.val", 0), ("V1'.val", 4)])

    def test_errores(self):
        casos = [
            ("X.a = Y.b", "E", ["T"]),                 # símbolo inexistente
            ("D.trad = D1.trad", "S", ["D", "D"]),     # ambiguo
            ("T0.trad = F.trad", "E", ["T"]),          # T0 no es el izquierdo
            ("E.trad = T2.trad", "E", ["T"]),          # solo hay un T
        ]
        for texto, izquierda, derecha in casos:
            with self.subTest(texto=texto), self.assertRaises(ErrorAccionSemantica):
                AccionSemantica.desde_texto(texto, izquierda, derecha)


class TestAccionesG1(unittest.TestCase):
    def setUp(self):
        self.gramatica, self.tabla = cargar(1)

    def test_una_accion_por_regla(self):
        self.assertEqual(self.tabla.acciones_de(0), [])  # E' -> E $
        for k in range(1, 7):
            self.assertEqual(len(self.tabla.acciones_de(k)), 1, f"r{k}")

    def test_todas_sintetizadas(self):
        for acciones in self.tabla.acciones.values():
            self.assertTrue(all(a.es_sintetizada for a in acciones))

    def test_evaluacion(self):
        suma, = self.tabla.acciones_de(1)       # E -> E + T
        self.assertEqual(posiciones(suma), [("E0.trad", 0), ("E1.trad", 1), ("T.trad", 3)])
        self.assertEqual(evaluar(suma, {"E1.trad": "a", "T.trad": "b"}), "a+b")

        producto, = self.tabla.acciones_de(3)   # T -> T * F
        self.assertEqual(evaluar(producto, {"T1.trad": "a", "F.trad": "b"}), "a*b")

        parentesis, = self.tabla.acciones_de(5)  # F -> ( E )
        self.assertEqual(evaluar(parentesis, {"E.trad": "a+b"}), "(a+b)")

        hoja, = self.tabla.acciones_de(6)       # F -> id
        self.assertEqual(evaluar(hoja, {"id.lexema": "x"}), "x")


class TestAccionesG2(unittest.TestCase):
    def setUp(self):
        self.gramatica, self.tabla = cargar(2)

    def test_produccion_sin_espacio_antes_de_punto_y_coma(self):
        # en el archivo dice "T id L;" y en la gramática "T id L ;"
        self.assertEqual(str(self.gramatica.producciones[2]), "D -> T id L ;")
        self.assertEqual(len(self.tabla.acciones_de(2)), 2)

    def test_heredados(self):
        herencia, traduccion = self.tabla.acciones_de(2)   # D -> T id L ;
        self.assertTrue(herencia.es_heredada)
        self.assertEqual(posiciones(herencia), [("L.tipo", 3), ("T.val", 1)])
        self.assertTrue(traduccion.es_sintetizada)

        herencia, _ = self.tabla.acciones_de(3)            # L -> , id L
        self.assertEqual(posiciones(herencia), [("L1.tipo", 3), ("L0.tipo", 0)])

    def test_evaluacion(self):
        concat, = self.tabla.acciones_de(1)
        self.assertEqual(evaluar(concat, {"D1.trad": "a = 0\n", "D2.trad": "b = 0.0\n"}),
                         "a = 0\nb = 0.0\n")

        _, traduccion = self.tabla.acciones_de(2)
        valores = {"id.lexema": "a", "T.val": 0, "L.trad": "b = 0\n"}
        self.assertEqual(evaluar(traduccion, valores), "a = 0\nb = 0\n")

        vacia, = self.tabla.acciones_de(4)                 # L -> ε
        self.assertEqual(evaluar(vacia, {}), "")

        flotante, = self.tabla.acciones_de(5)
        entero, = self.tabla.acciones_de(6)
        self.assertEqual(evaluar(flotante, {}), 0.0)
        self.assertEqual(evaluar(entero, {}), 0)


class TestAccionesG3(unittest.TestCase):
    def setUp(self):
        self.gramatica, self.tabla = cargar(3)

    def test_apostrofo_tipografico_en_gramatica(self):
        # la gramática usa V’ y las acciones V'
        self.assertEqual(str(self.gramatica.producciones[3]), "V’ -> [ nint ] V’")
        herencia, valor = self.tabla.acciones_de(3)
        self.assertEqual(posiciones(herencia), [("V1'.base", 4), ("V'.base", 0)])
        self.assertEqual(posiciones(valor), [("V'.val", 0), ("V1'.val", 4), ("nint.lexema", 2)])

    def test_heredados(self):
        heredadas = [str(a.destino) for acciones in self.tabla.acciones.values()
                     for a in acciones if a.es_heredada]
        self.assertEqual(heredadas, ["V.tipo", "V'.base", "V1'.base"])

    def test_evaluacion(self):
        _, valor = self.tabla.acciones_de(3)
        interior = evaluar(valor, {"V1'.val": 0, "nint.lexema": "5"})
        self.assertEqual(interior, "[0 for _ in range(5)]")
        exterior = evaluar(valor, {"V1'.val": interior, "nint.lexema": "5"})
        self.assertEqual(exterior, "[[0 for _ in range(5)] for _ in range(5)]")

        _, traduccion = self.tabla.acciones_de(2)          # V -> id V’
        self.assertEqual(evaluar(traduccion, {"id.lexema": "a", "V'.val": Caracter("")}),
                         "a = ''")


class TestErroresDeArchivo(unittest.TestCase):
    def setUp(self):
        self.gramatica, _ = cargar(1)

    def test_errores(self):
        casos = {
            "produccion inexistente": "E→E-T\n{E.trad = T.trad}",
            "accion sin produccion": "{E.trad = T.trad}",
            "sin llave de cierre": "E→T\n{E.trad = T.trad",
            "simbolo no declarado": "E→E#T",
            "produccion repetida": "E→T\n{E.trad = T.trad}\nE→T",
        }
        for nombre, texto in casos.items():
            with self.subTest(nombre), self.assertRaises(ErrorAccionSemantica) as ctx:
                TablaAcciones(self.gramatica).cargar_desde_texto(texto)
            self.assertIsNotNone(ctx.exception.linea)


if __name__ == "__main__":
    unittest.main()
