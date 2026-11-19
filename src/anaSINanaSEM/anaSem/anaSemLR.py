"""
Analizador sintáctico-semántico LR.

Usa el mismo algoritmo LR de AnaSinLR, pero en la pila de valores apila
NodoSemantico (construyendo así el árbol de análisis) y en cada reducción
ejecuta las acciones semánticas de la regla:

1. Se asocia cada acción al atributo destino (del padre si es sintetizado,
   de un hijo si es heredado).
2. Se evalúan los heredados nuevos; luego se reintentan los pendientes de
   reducciones anteriores (un heredado recién definido puede completarlos);
   al final, los sintetizados nuevos.
3. Lo que todavía no se puede calcular queda pendiente (evaluación diferida).

Por cada paso, hist_semantica guarda las líneas que explican qué se hizo, en
paralelo a hist_pila / hist_entrada / hist_salida.
"""

from ..anaSinLR import AnaSinLR
from .atributo import AtributoPendiente, ErrorSemantico, formatear_valor
from .nodo_semantico import NodoSemantico


class AnaSemLR(AnaSinLR):
    def __init__(self, tiraTokens, gramatica, tabla_acciones):
        super().__init__(tiraTokens, gramatica)
        self.tabla_acciones = tabla_acciones
        self._reiniciar_semantica()

    def _reiniciar_semantica(self):
        self.hist_semantica = []        # por paso: lista de líneas
        self.errores_semanticos = []
        self.raiz = None
        self._pendientes = []           # Atributos con regla aún sin valor

    # ------------------------------------------------------------------
    # Análisis
    # ------------------------------------------------------------------
    def analizar(self, mostrar=True):
        self._reiniciar_semantica()
        try:
            aceptada = super().analizar(mostrar=False)
        except SyntaxError:
            if mostrar:
                self.mostrar_traza()
            raise

        self.raiz = self.pila_valores[-1] if self.pila_valores else None
        self._finalizar()
        if mostrar:
            self.mostrar_traza()
        return aceptada

    @property
    def traduccion(self):
        """Atributo `trad` de la raíz, si la gramática lo calcula."""
        return self.raiz.valor("trad") if self.raiz is not None else None

    # ------------------------------------------------------------------
    # Ganchos de AnaSinLR
    # ------------------------------------------------------------------
    def _registrar(self, entrada, puntero, accion):
        super()._registrar(entrada, puntero, accion)
        self.hist_semantica.append([])

    def _valor_desplazado(self, token):
        return NodoSemantico.hoja(token)

    def _valor_reducido(self, numero, produccion, valores):
        padre = NodoSemantico(produccion.izquierda, valores, regla=numero)
        nodos = [padre] + list(valores)
        lineas = self.hist_semantica[-1]

        nuevos = []
        for accion in self.tabla_acciones.acciones_de(numero):
            destino = nodos[accion.destino.posicion].atributo(accion.destino.atributo)
            try:
                destino.definir(accion, nodos)
            except ErrorSemantico as error:
                self._error(lineas, str(error))
                continue
            nuevos.append((accion, destino))

        for accion, destino in nuevos:
            if accion.es_heredada:
                self._evaluar(lineas, accion, destino)

        self._reintentar_pendientes(lineas, excepto=[d for _, d in nuevos])

        for accion, destino in nuevos:
            if accion.es_sintetizada:
                self._evaluar(lineas, accion, destino)

        return padre

    # ------------------------------------------------------------------
    # Evaluación diferida
    # ------------------------------------------------------------------
    def _evaluar(self, lineas, accion, destino):
        try:
            valor = destino.obtener()
        except AtributoPendiente:
            # se nombran como en la acción (L0.tipo), no como el nodo (L.tipo)
            faltan = [
                str(ref) for ref in accion.dependencias()
                if not destino.nodos[ref.posicion].atributo(ref.atributo).calculado
            ]
            faltan = ", ".join(dict.fromkeys(faltan)) or "?"
            lineas.append(f"{accion}  ⇒  pendiente (falta {faltan})")
            self._pendientes.append(destino)
        except ErrorSemantico as error:
            self._error(lineas, f"{accion}: {error}")
        else:
            lineas.append(f"{accion}  ⇒  {accion.destino} = {formatear_valor(valor)}")

    def _reintentar_pendientes(self, lineas, excepto=()):
        for atributo in list(self._pendientes):
            if atributo in excepto:
                continue
            try:
                listo = atributo.intentar()
            except ErrorSemantico as error:
                self._pendientes.remove(atributo)
                self._error(lineas, str(error))
                continue
            if listo:
                self._pendientes.remove(atributo)
                # L⟨, b⟩.trad: entre ⟨ ⟩, los tokens que cubre ese nodo
                nombre = f"{atributo.nodo.simbolo}⟨{atributo.nodo.cobertura()}⟩.{atributo.nombre}"
                lineas.append(f"   ↳ {nombre} = {formatear_valor(atributo.valor)}")

    def _finalizar(self):
        lineas = self.hist_semantica[-1] if self.hist_semantica else []
        self._reintentar_pendientes(lineas)
        for atributo in self._pendientes:
            faltan = ", ".join(str(f) for f in atributo.faltantes()) or "?"
            self._error(
                lineas,
                f"No se pudo calcular {atributo}: ninguna acción define {faltan}.")
        self._pendientes = []
        if self.raiz is not None and lineas is not None:
            traduccion = self.traduccion
            if traduccion is not None:
                lineas.append(f"Traducción: {formatear_valor(traduccion)}")

    def _error(self, lineas, mensaje):
        self.errores_semanticos.append(mensaje)
        lineas.append(f"error semántico: {mensaje}")

    # ------------------------------------------------------------------
    # Presentación en consola
    # ------------------------------------------------------------------
    def mostrar_traza(self):
        print(f"{'PILA':<40}{'ENTRADA':<35}{'SALIDA':<30}SEMÁNTICA")
        print("-" * 140)
        for pila, entrada, salida, semantica in zip(
            self.hist_pila, self.hist_entrada, self.hist_salida, self.hist_semantica
        ):
            lineas = semantica or [""]
            print(f"{self._pila_texto(pila):<40}{' '.join(entrada):<35}{salida:<30}{lineas[0]}")
            for linea in lineas[1:]:
                print(f"{'':<105}{linea}")
        if self.raiz is not None:
            print("\nÁrbol anotado:")
            print(self.raiz.a_texto())
        if self.errores_semanticos:
            print("\nErrores semánticos:")
            for error in self.errores_semanticos:
                print(f"  - {error}")

    @staticmethod
    def _pila_texto(pila):
        return " ".join(str(elemento) for elemento in pila)
