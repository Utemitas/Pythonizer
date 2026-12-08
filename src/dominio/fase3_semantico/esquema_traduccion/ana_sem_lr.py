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

import re

from dominio.fase2_sintactico.analizador_lr.ana_sin_lr import AnaSinLR
from dominio.fase3_semantico.esquema_traduccion.atributo import AtributoPendiente, ErrorSemantico, formatear_valor
from dominio.fase3_semantico.esquema_traduccion.nodo_semantico import NodoSemantico
from dominio.fase1_lexico.modelo.simbolos import Simbolos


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
        self.tabla_simbolos = []
        self._simbolos_por_nombre = {}
        self._metodo_actual = ""
        self.errores_tipos = []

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

        self._actualizar_tabla_simbolos(padre, produccion)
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

    # ------------------------------------------------------------------
    # Tabla de símbolos y comprobación de tipos
    # ------------------------------------------------------------------
    @staticmethod
    def _normalizar_identificador(nombre):
        nombre = str(nombre).strip()
        limpio = nombre.replace("$", "").replace("_", "")
        return limpio or "var"

    @staticmethod
    def _linea_nodo(nodo):
        hojas = [h for h in nodo.recorrer() if h.es_hoja]
        if hojas:
            token = hojas[0].token
            return getattr(token, "linea", 1)
        return 1

    @staticmethod
    def _tipo_literal(expresion):
        texto = str(expresion).strip()
        if not texto:
            return ""
        if texto in ("True", "False"):
            return "boolean"
        if texto == "None":
            return "null"
        if texto.startswith(("'", '"')):
            return "char" if len(texto) >= 3 and texto[0] == "'" else "String"
        if texto.startswith("[") or texto.startswith("{"):
            return "array"
        if re.match(r"^[+-]?\d+\.\d*([Ee][+-]?\d+)?$", texto):
            return "double"
        if re.match(r"^[+-]?(\d+|0[oObBxX][0-9A-Fa-f]+)$", texto):
            return "int"
        if " and " in texto or " or " in texto or texto.startswith("not "):
            return "boolean"
        return "desconocido"

    @staticmethod
    def _tipo_python(tipo_java):
        tipo_java = str(tipo_java).strip()
        return {
            "byte": "byte", "short": "short", "int": "int",
            "long": "long", "float": "float", "double": "double",
            "char": "char", "boolean": "boolean", "String": "String",
            "str": "String", "Scanner": "Scanner", "object": "Object",
        }.get(tipo_java, tipo_java)

    def _registrar_simbolo(self, nombre, tipo, valor, categoria="variable", linea=1):
        nombre = self._normalizar_identificador(nombre)
        if nombre in ("", "self", "cls"):
            return
        clave = (self._metodo_actual, nombre)
        existente = self._simbolos_por_nombre.get(clave)
        if existente is not None:
            existente.contador += 1
            if tipo:
                existente.tipo_dato = tipo
            if valor is not None:
                existente.valor = valor
            existente.metodo_funcion = self._metodo_actual or "(clase)"
            return

        simbolo = Simbolos(
            nombre,
            linea,
            tipo_dato=tipo,
            valor=valor,
            metodo_funcion=self._metodo_actual or "(clase)",
            categoria=categoria,
        )
        self._simbolos_por_nombre[clave] = simbolo
        self.tabla_simbolos.append(simbolo)

    def _agregar_error_tipo(self, linea, descripcion):
        mensaje = f"Línea {linea}: {descripcion}"
        if mensaje not in self.errores_tipos:
            self.errores_tipos.append(mensaje)
        if mensaje not in self.errores_semanticos:
            self.errores_semanticos.append(mensaje)

    def _actualizar_tabla_simbolos(self, padre, produccion):
        linea = self._linea_nodo(padre)
        izquierda = produccion.izquierda

        if izquierda == "Miembro":
            trad = padre.valor("trad", "")
            texto = str(trad)
            coincidencia = re.search(r"(?m)^def ([A-Za-z_$][A-Za-z0-9_$]*)", texto)
            if coincidencia:
                nombre = coincidencia.group(1)
                self._registrar_simbolo(nombre, "funcion", texto, "metodo", linea)
                self._metodo_actual = nombre

        if izquierda == "DeclVarL":
            tipo_nodo = next(
                (h for h in padre.hijos if h.simbolo in (
                    "Tipo", "TipoBase", "TipoPrim",
                )),
                None,
            )
            tipo = ""
            if tipo_nodo is not None:
                tipo = self._tipo_python(tipo_nodo.valor("trad", ""))

            trad = str(padre.valor("trad", "") or "")
            if tipo == "Scanner" or not trad:
                return
            for declaracion in trad.splitlines():
                declaracion = declaracion.strip()
                if not declaracion:
                    continue
                if "=" in declaracion:
                    nombre, valor = (p.strip() for p in declaracion.split("=", 1))
                    tipo_valor = self._tipo_literal(valor)
                    if tipo_valor != "desconocido" and tipo not in (
                        "float", "double", "char", "String", "boolean", "array",
                    ):
                        if tipo in ("byte", "short", "int", "long") and tipo_valor not in (
                            "int", "desconocido",
                        ):
                            self._agregar_error_tipo(
                                linea,
                                f"No se puede asignar {tipo_valor} a la variable "
                                f"{nombre!r} de tipo {tipo}",
                            )
                    self._registrar_simbolo(nombre, tipo or tipo_valor, valor, "variable", linea)
                else:
                    nombre = declaracion
                    self._registrar_simbolo(nombre, tipo, "None", "variable", linea)

        if izquierda == "Param":
            trad = str(padre.valor("trad", "") or "").strip()
            if trad:
                self._registrar_simbolo(trad, "desconocido", None, "parametro", linea)

        if izquierda == "Asig":
            trad = str(padre.valor("trad", "") or "").strip()
            if "=" not in trad:
                return
            destino, expresion = (p.strip() for p in trad.split("=", 1))
            destino = destino.strip()
            simbolo = self._simbolos_por_nombre.get((self._metodo_actual, destino))
            if simbolo is None:
                simbolo = self._simbolos_por_nombre.get(("", destino))
            if simbolo is not None:
                tipo_valor = self._tipo_literal(expresion)
                if tipo_valor not in ("desconocido", "null"):
                    tipo_destino = simbolo.tipo_dato
                    compatibles = (
                        tipo_destino in ("float", "double") and tipo_valor in ("int", "float", "double")
                    ) or tipo_destino == tipo_valor
                    if not compatibles:
                        self._agregar_error_tipo(
                            linea,
                            f"Asignación incompatible: {tipo_valor} no es compatible "
                            f"con {tipo_destino} en {destino}",
                        )
                simbolo.valor = expresion

    def _contextualizar_simbolos(self):
        if self.raiz is None:
            return

        metodos = []
        metodos_por_nombre = {}
        for nodo in self.raiz.recorrer():
            if nodo.simbolo != "Miembro":
                continue
            trad = str(nodo.valor("trad", "") or "")
            coincidencia = re.search(r"(?m)^def ([A-Za-z_$][A-Za-z0-9_$]*)", trad)
            if not coincidencia:
                continue
            metodo = coincidencia.group(1)
            metodos.append((metodo, nodo))

        # Conserva las filas de métodos y reconstruye los ámbitos locales.
        filas_metodos = [
            simbolo for simbolo in self.tabla_simbolos
            if simbolo.categoria == "metodo"
        ]
        filas_otras = [
            simbolo for simbolo in self.tabla_simbolos
            if simbolo.categoria not in ("variable", "parametro")
            and simbolo.categoria != "metodo"
        ]
        self.tabla_simbolos = filas_otras + filas_metodos
        self._simbolos_por_nombre = {
            ("(clase)" if simbolo.metodo_funcion == "(clase)" else simbolo.metodo_funcion,
             simbolo.nombre): simbolo
            for simbolo in filas_otras + filas_metodos
        }

        for metodo, nodo in metodos:
            metodo_simbolo = next(
                (simbolo for simbolo in filas_metodos if simbolo.nombre == metodo),
                None,
            )
            if metodo_simbolo is not None:
                metodo_simbolo.metodo_funcion = "(clase)"
                metodos_por_nombre[metodo] = metodo_simbolo

            for descendiente in nodo.recorrer():
                linea = self._linea_nodo(descendiente)

                if descendiente.simbolo == "Param":
                    nombre = str(descendiente.valor("trad", "") or "").strip()
                    nombre = self._normalizar_identificador(nombre)
                    if nombre:
                        simbolo = Simbolos(
                            nombre,
                            linea,
                            tipo_dato="desconocido",
                            valor=None,
                            metodo_funcion=metodo,
                            categoria="parametro",
                        )
                        self.tabla_simbolos.append(simbolo)
                        self._simbolos_por_nombre[(metodo, nombre)] = simbolo

                if descendiente.simbolo == "DeclVarL":
                    tipo = ""
                    tipo_nodo = next(
                        (h for h in descendiente.hijos if h.simbolo in (
                            "Tipo", "TipoBase", "TipoPrim",
                        )),
                        None,
                    )
                    if tipo_nodo is not None:
                        tipo = self._tipo_python(tipo_nodo.valor("trad", ""))

                    declaracion = str(descendiente.valor("trad", "") or "")
                    for texto in declaracion.splitlines():
                        texto = texto.strip()
                        if not texto:
                            continue
                        if "=" in texto:
                            nombre, valor = (parte.strip() for parte in texto.split("=", 1))
                        else:
                            nombre, valor = texto, "None"
                        nombre = self._normalizar_identificador(nombre)
                        if not nombre:
                            continue
                        clave = (metodo, nombre)
                        simbolo = self._simbolos_por_nombre.get(clave)
                        if simbolo is None:
                            simbolo = Simbolos(
                                nombre,
                                linea,
                                tipo_dato=tipo or self._tipo_literal(valor),
                                valor=valor,
                                metodo_funcion=metodo,
                                categoria="variable",
                            )
                            self.tabla_simbolos.append(simbolo)
                            self._simbolos_por_nombre[clave] = simbolo
                        else:
                            simbolo.contador += 1
                            simbolo.valor = valor
                            if tipo:
                                simbolo.tipo_dato = tipo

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
        self._contextualizar_simbolos()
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
