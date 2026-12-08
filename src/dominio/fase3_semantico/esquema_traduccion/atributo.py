"""
Atributo con evaluación diferida.

En un análisis LR (ascendente) un atributo heredado se define *después* de
que se redujo el símbolo que lo usa. Ejemplo con  D → T id L ;  {L.tipo = T.val}:
cuando se reduce  L → , id L  todavía no se conoce L.tipo, porque D se reduce
más tarde.

Por eso cada atributo es una celda que guarda la regla que lo calcula y los
nodos de la producción donde se definió. Si al evaluarla falta un valor,
queda PENDIENTE y se vuelve a intentar cuando se define lo que le faltaba.
"""

from dominio.fase3_semantico.esquema_traduccion.expresion_semantica import Caracter


class AtributoPendiente(Exception):
    """Un valor que se necesita todavía no se puede calcular."""

    def __init__(self, faltante):
        self.faltante = faltante        # Atributo (o descripción) que falta
        super().__init__(f"falta {faltante}")


class ErrorSemantico(Exception):
    """Error al evaluar una acción (ciclo, tipos incompatibles, etc.)."""


SIN_REGLA = "sin regla"
PENDIENTE = "pendiente"
EVALUANDO = "evaluando"
CALCULADO = "calculado"


class Atributo:
    def __init__(self, nodo, nombre, valor=None, calculado=False):
        self.nodo = nodo                # NodoSemantico dueño (X en X.nombre)
        self.nombre = nombre
        self.valor = valor
        self.estado = CALCULADO if calculado else SIN_REGLA
        self.accion = None              # AccionSemantica que lo define
        self.nodos = None               # [padre, hijo1, ..., hijon] de esa regla

    # ------------------------------------------------------------------
    def definir(self, accion, nodos):
        """Asocia la regla que calcula este atributo (aún no la evalúa)."""
        if self.estado != SIN_REGLA:
            raise ErrorSemantico(
                f"El atributo {self} se definió dos veces "
                f"({self.accion} y {accion}).")
        self.accion = accion
        self.nodos = nodos
        self.estado = PENDIENTE

    def obtener(self):
        """Devuelve el valor, calculándolo (y lo que necesite) si hace falta.
        Lanza AtributoPendiente si algo de lo que depende no está definido."""
        if self.estado == CALCULADO:
            return self.valor
        if self.estado == SIN_REGLA:
            raise AtributoPendiente(self)
        if self.estado == EVALUANDO:
            raise ErrorSemantico(f"Dependencia circular al calcular {self}.")

        self.estado = EVALUANDO
        try:
            valor = self.accion.ejecutar(self._obtener_referencia)
        except AtributoPendiente:
            self.estado = PENDIENTE
            raise
        except ErrorSemantico:
            self.estado = PENDIENTE
            raise
        except ValueError as error:      # p. ej. concatenar un valor inválido
            self.estado = PENDIENTE
            raise ErrorSemantico(f"{self.accion}: {error}") from error

        self.valor = valor
        self.estado = CALCULADO
        return valor

    def intentar(self):
        """Como obtener(), pero sin excepción si sigue pendiente.
        Devuelve True si quedó calculado."""
        try:
            self.obtener()
        except AtributoPendiente:
            return False
        return True

    def _obtener_referencia(self, referencia):
        nodo = self.nodos[referencia.posicion]
        return nodo.atributo(referencia.atributo).obtener()

    # ------------------------------------------------------------------
    @property
    def calculado(self):
        return self.estado == CALCULADO

    def faltantes(self):
        """Atributos sin regla de los que depende (para explicar un pendiente)."""
        if self.estado == SIN_REGLA:
            return [self]
        if self.estado != PENDIENTE:
            return []
        faltan = []
        for referencia in self.accion.dependencias():
            atributo = self.nodos[referencia.posicion].atributo(referencia.atributo)
            for faltante in atributo.faltantes():
                if faltante not in faltan:
                    faltan.append(faltante)
        return faltan

    def __str__(self):
        return f"{self.nodo.simbolo}.{self.nombre}"


def formatear_valor(valor):
    """Valor como se muestra en la corrida: cadenas entre comillas con \\n
    visible, caracteres con comilla simple y números tal cual."""
    if isinstance(valor, Caracter):
        return valor.como_texto()
    if isinstance(valor, str):
        return '"' + valor.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t") + '"'
    return str(valor)
