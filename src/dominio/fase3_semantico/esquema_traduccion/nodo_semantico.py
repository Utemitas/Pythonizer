"""
Nodo del árbol de análisis sintáctico anotado.

Es lo que se apila en la pila de valores del analizador LR semántico:
- al desplazar un token, un nodo hoja con su atributo léxico `lexema`;
- al reducir A → X1..Xn, un nodo A cuyos hijos son los nodos de X1..Xn.

Al aceptar, el nodo del símbolo inicial es la raíz del árbol.
"""

from dominio.fase3_semantico.esquema_traduccion.atributo import Atributo, formatear_valor


class NodoSemantico:
    def __init__(self, simbolo, hijos=None, token=None, regla=None):
        self.simbolo = simbolo
        self.hijos = list(hijos or [])
        self.token = token              # solo en hojas (terminales)
        self.regla = regla              # número de regla con que se redujo
        self.padre = None
        self.atributos = {}             # nombre -> Atributo

        for hijo in self.hijos:
            hijo.padre = self

        if token is not None:
            self.atributos["lexema"] = Atributo(
                self, "lexema", getattr(token, "lexema", str(token)), calculado=True)

    @classmethod
    def hoja(cls, token):
        return cls(getattr(token, "tipo", str(token)), token=token)

    @property
    def es_hoja(self):
        return self.token is not None

    def atributo(self, nombre):
        """Atributo `nombre`, creándolo vacío (sin regla) si no existía."""
        if nombre not in self.atributos:
            self.atributos[nombre] = Atributo(self, nombre)
        return self.atributos[nombre]

    def valor(self, nombre, defecto=None):
        """Valor ya calculado de un atributo, o `defecto`."""
        atributo = self.atributos.get(nombre)
        return atributo.valor if atributo is not None and atributo.calculado else defecto

    def cobertura(self):
        """Lexemas de las hojas del subárbol (`, b` para L -> , id L);
        'ε' si el nodo no cubre ningún token."""
        lexemas = [nodo.valor("lexema") for nodo in self.recorrer() if nodo.es_hoja]
        return " ".join(lexemas) if lexemas else "ε"

    def recorrer(self):
        """Todos los nodos del subárbol, en preorden."""
        yield self
        for hijo in self.hijos:
            yield from hijo.recorrer()

    # ------------------------------------------------------------------
    def etiqueta(self):
        """`T [val=0]`, `id [lexema="a"]`: símbolo con sus atributos."""
        partes = []
        for nombre, atributo in self.atributos.items():
            valor = formatear_valor(atributo.valor) if atributo.calculado else "?"
            partes.append(f"{nombre}={valor}")
        return f"{self.simbolo} [{', '.join(partes)}]" if partes else self.simbolo

    def a_texto(self, prefijo="", ultimo=True, raiz=True):
        """Árbol anotado en texto, con ramas ├── └──."""
        if raiz:
            linea = self.etiqueta()
            hijo_prefijo = ""
        else:
            linea = prefijo + ("└── " if ultimo else "├── ") + self.etiqueta()
            hijo_prefijo = prefijo + ("    " if ultimo else "│   ")
        lineas = [linea]
        for i, hijo in enumerate(self.hijos):
            lineas.append(hijo.a_texto(hijo_prefijo, i == len(self.hijos) - 1, False))
        return "\n".join(lineas)

    def __repr__(self):
        return f"NodoSemantico({self.etiqueta()})"
