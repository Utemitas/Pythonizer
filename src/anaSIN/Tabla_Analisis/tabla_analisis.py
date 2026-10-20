ERROR = "error"


class TablaAnalisis:
    """
    Algoritmo de construccion de la tabla de analisis sintactico SLR(1).

    Recibe (regla 1) la coleccion canonica ya construida, junto con la
    gramatica aumentada y los siguientes ya calculados, y arma:

      - acciones[(i, a)]  : 'dj' (desplazar), 'rk' (reducir) o 'aceptar'
                            para el estado i y el terminal a (incluye '$').
      - ir_a[(i, A)]      : j, para el estado i y el no terminal A.

    Toda entrada que no este definida es 'error' (regla 4).
    Si dos reglas escriben acciones distintas en la misma celda, la
    gramatica no es SLR(1): se guarda en self.conflictos y no se
    sobrescribe la accion que ya estaba.
    """

    def __init__(self, gramatica, coleccion, siguientes):
        self.gramatica = gramatica
        self.coleccion = coleccion
        self.siguientes = siguientes

        self.acciones = {}
        self.ir_a = {}
        # (estado, terminal) -> lista con TODAS las acciones en pugna
        self.conflictos = {}

        # k = numero de regla = posicion en gramatica.producciones
        # (la produccion aumentada S' -> S es la regla 0).
        self._numero_regla = {
            id(produccion): k
            for k, produccion in enumerate(gramatica.producciones)
        }

        self.columnas_terminales = self._ordenar_terminales()
        self.columnas_no_terminales = self._ordenar_no_terminales()

    # ------------------------------------------------------------------
    # Construccion
    # ------------------------------------------------------------------
    def construir(self):
        self.acciones = {}
        self.ir_a = {}
        self.conflictos = {}

        inicial = self.gramatica.simbolo_inicial
        terminales = self.gramatica.terminales

        # Reglas 2a y 3: recorrer las transiciones ir_a(Ii, X) = Ij
        for (i, simbolo), j in self.coleccion.transiciones.items():
            if simbolo in terminales:
                self._poner_accion(i, simbolo, f"d{j}")           # 2a
            else:
                self.ir_a[(i, simbolo)] = j                       # 3

        # Regla 2b: [A -> alfa .] en Ii  =>  reducir en SIGUIENTE(A)
        for i, estado in enumerate(self.coleccion.estados):
            for elemento in estado.elementos:
                produccion = elemento.produccion

                if not elemento.esta_punto_final():
                    continue
                if produccion.izquierda == inicial:               # no aplica para S'
                    continue

                k = self._numero_regla[id(produccion)]
                for a in sorted(self.siguientes.obtener(produccion.izquierda)):
                    self._poner_accion(i, a, f"r{k}")

        # Regla 2c: ir_a(Ii, $) = aceptar
        for i in self.coleccion.estados_aceptacion:
            self._poner_accion(i, '$', "aceptar")

        return self

    def _poner_accion(self, estado, terminal, accion):
        celda = (estado, terminal)
        actual = self.acciones.get(celda)

        if actual is None:
            self.acciones[celda] = accion
        elif actual != accion:
            en_pugna = self.conflictos.setdefault(celda, [actual])
            if accion not in en_pugna:
                en_pugna.append(accion)

    # ------------------------------------------------------------------
    # Consulta (regla 4: lo no definido es error)
    # ------------------------------------------------------------------
    def obtener_accion(self, estado, terminal):
        return self.acciones.get((estado, terminal), ERROR)

    def obtener_ir_a(self, estado, no_terminal):
        return self.ir_a.get((estado, no_terminal), ERROR)

    def es_slr1(self):
        return not self.conflictos

    # ------------------------------------------------------------------
    # Presentacion
    # ------------------------------------------------------------------
    def _ordenar_terminales(self):
        """Terminales en orden de aparicion en las producciones y '$' al final."""
        orden = []
        for produccion in self.gramatica.producciones:
            for simbolo in produccion.derecha:
                if (
                    simbolo in self.gramatica.terminales
                    and simbolo != '$'
                    and simbolo not in orden
                ):
                    orden.append(simbolo)
        return orden + ['$']

    def _ordenar_no_terminales(self):
        """No terminales en orden de aparicion, sin el simbolo aumentado."""
        inicial = self.gramatica.simbolo_inicial
        orden = []
        for produccion in self.gramatica.producciones:
            for simbolo in [produccion.izquierda] + list(produccion.derecha):
                if (
                    simbolo in self.gramatica.no_terminales
                    and simbolo != inicial
                    and simbolo not in orden
                ):
                    orden.append(simbolo)
        return orden

    def _texto_celda(self, estado, terminal):
        celda = (estado, terminal)
        if celda in self.conflictos:
            return "/".join(self.conflictos[celda])
        return self.acciones.get(celda, "")

    def a_texto(self):
        encabezado = (
            ["Estado"]
            + self.columnas_terminales
            + self.columnas_no_terminales
        )

        filas = []
        for i in range(len(self.coleccion.estados)):
            fila = [str(i)]
            fila += [self._texto_celda(i, a) for a in self.columnas_terminales]
            fila += [
                str(self.ir_a[(i, A)]) if (i, A) in self.ir_a else ""
                for A in self.columnas_no_terminales
            ]
            filas.append(fila)

        anchos = [
            max(len(encabezado[c]), *(len(f[c]) for f in filas))
            for c in range(len(encabezado))
        ]

        def formatear(fila):
            return " | ".join(valor.center(anchos[c]) for c, valor in enumerate(fila))

        lineas = [formatear(encabezado), "-+-".join("-" * a for a in anchos)]
        lineas += [formatear(f) for f in filas]
        return "\n".join(lineas)

    def mostrar_reglas(self):
        return "\n".join(
            f"r{k}: {produccion}"
            for k, produccion in enumerate(self.gramatica.producciones)
        )

    def mostrar_conflictos(self):
        if not self.conflictos:
            return "Sin conflictos: la gramatica es SLR(1)."

        lineas = ["La gramatica NO es SLR(1). Acciones contradictorias:"]
        for (estado, terminal), acciones in sorted(self.conflictos.items()):
            lineas.append(
                f"  estado {estado}, simbolo '{terminal}': {' vs '.join(acciones)}"
            )
        return "\n".join(lineas)

    def mostrar(self):
        print(self.mostrar_reglas())
        print()
        print(self.a_texto())
        print()
        print(self.mostrar_conflictos())
