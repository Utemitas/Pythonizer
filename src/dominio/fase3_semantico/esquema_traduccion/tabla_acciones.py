"""
Lectura del archivo de acciones semánticas (AccionesG*.txt).

Formato: una producción seguida de sus acciones, una por línea entre llaves.

    D → T id L;
    {L.tipo = T.val }
    {D.trad = id.lexema + " = " + T.val + "\\n" + L.trad }

Cada producción del archivo se empareja con la de la gramática por su
estructura (lado izquierdo + símbolos del derecho), no por su texto, así que
da igual si trae o no espacios (`T id L;` == `T id L ;`) o si usa ’ en vez
de '. Las acciones quedan indexadas por el número de regla, el mismo que usa
la tabla de análisis (rk).
"""

from dominio.fase3_semantico.esquema_traduccion.accion_semantica import AccionSemantica
from dominio.fase3_semantico.esquema_traduccion.expresion_semantica import ErrorAccionSemantica, normalizar

EPSILON = "ε"


class TablaAcciones:
    def __init__(self, gramatica):
        self.gramatica = gramatica
        self.acciones = {}          # número de regla -> [AccionSemantica]
        self.texto = ""             # contenido del archivo, para mostrarlo

        # símbolos normalizados -> nombre real en la gramática (V' -> V’)
        self._real = {}
        for simbolo in gramatica.no_terminales | gramatica.terminales:
            self._real[normalizar(simbolo)] = simbolo
        self._simbolos_ordenados = sorted(self._real, key=len, reverse=True)

        self._regla = {
            self._clave(p.izquierda, p.derecha): k
            for k, p in enumerate(gramatica.producciones)
        }

    # ------------------------------------------------------------------
    # Carga
    # ------------------------------------------------------------------
    def cargar_desde_txt(self, ruta):
        with open(ruta, "r", encoding="utf-8") as archivo:
            return self.cargar_desde_texto(archivo.read())

    def cargar_desde_texto(self, texto):
        self.texto = texto
        self.acciones = {}
        regla = None

        for linea, contenido in enumerate(texto.splitlines(), start=1):
            contenido = contenido.strip()
            if not contenido or contenido.startswith("#"):
                continue

            if contenido.startswith("{"):
                if regla is None:
                    raise ErrorAccionSemantica(
                        "Acción sin producción: debe ir debajo de una producción.", linea)
                if not contenido.endswith("}"):
                    raise ErrorAccionSemantica("Falta la llave de cierre '}'.", linea)
                produccion = self.gramatica.producciones[regla]
                accion = AccionSemantica.desde_texto(
                    contenido[1:-1],
                    normalizar(produccion.izquierda),
                    [normalizar(s) for s in produccion.derecha if s != EPSILON],
                    linea,
                )
                self.acciones[regla].append(accion)
            else:
                regla = self._buscar_regla(contenido, linea)
                if regla in self.acciones:
                    raise ErrorAccionSemantica(
                        f"La producción '{contenido}' ya tenía acciones.", linea)
                self.acciones[regla] = []

        return self

    def _buscar_regla(self, texto, linea):
        texto = normalizar(texto)
        separador = "->" if "->" in texto else "→"
        if separador not in texto:
            raise ErrorAccionSemantica(
                f"Se esperaba una producción (A → α) o una acción {{...}}: '{texto}'.",
                linea)
        izquierda, derecha = (parte.strip() for parte in texto.split(separador, 1))
        simbolos = self._separar(derecha, linea)

        clave = (izquierda, tuple(s for s in simbolos if s != EPSILON))
        if clave not in self._regla:
            raise ErrorAccionSemantica(
                f"La producción '{texto}' no existe en la gramática.", linea)
        return self._regla[clave]

    def _separar(self, derecha, linea):
        """Separa el lado derecho en símbolos de la gramática; los pedazos
        sin espacios se cortan por el símbolo más largo (`L;` -> L ;)."""
        simbolos = []
        for pedazo in derecha.split():
            pos = 0
            while pos < len(pedazo):
                if pedazo.startswith(EPSILON, pos):
                    simbolos.append(EPSILON)
                    pos += len(EPSILON)
                    continue
                for simbolo in self._simbolos_ordenados:
                    if pedazo.startswith(simbolo, pos):
                        simbolos.append(simbolo)
                        pos += len(simbolo)
                        break
                else:
                    raise ErrorAccionSemantica(
                        f"Símbolo no declarado en la gramática: '{pedazo[pos:]}'.", linea)
        return simbolos

    @staticmethod
    def _clave(izquierda, derecha):
        return (normalizar(izquierda),
                tuple(normalizar(s) for s in derecha if s != EPSILON))

    # ------------------------------------------------------------------
    # Consulta
    # ------------------------------------------------------------------
    def acciones_de(self, regla):
        """Acciones de la regla k (lista vacía si no tiene)."""
        return self.acciones.get(regla, [])

    def __str__(self):
        lineas = []
        for k, produccion in enumerate(self.gramatica.producciones):
            acciones = self.acciones_de(k)
            if acciones:
                lineas.append(f"r{k}: {produccion}")
                lineas += [f"      {accion}" for accion in acciones]
        return "\n".join(lineas)
