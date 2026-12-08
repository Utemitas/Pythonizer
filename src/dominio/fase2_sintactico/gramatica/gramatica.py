from dominio.fase2_sintactico.gramatica.produccion import Produccion

class Gramatica:
    def __init__(self):
        self.no_terminales = set()
        self.terminales = set()
        self.producciones = []
        self.producciones_por_no_terminal = {}
        self.simbolo_inicial = None
        self.aumentado = None

    def cargar_desde_txt(self, nombre_archivo):
        with open(nombre_archivo, 'r', encoding='utf-8') as archivo:
            lineas = [
                linea.strip()
                for linea in archivo
                if linea.strip() and not linea.strip().startswith('#')
            ]

        if len(lineas) < 3:
            raise ValueError(
                "El archivo debe contener al menos 3 lineas."
            )

        self.no_terminales = set(lineas[0].split())

        if not self.no_terminales:
            raise ValueError("No se encontraron no terminales.")

        self.terminales = set(lineas[1].split())

        self.simbolo_inicial = lineas[0].split()[0]


        separador = '->' if '->' in lineas[2] else '→'
        izquierda = lineas[2].split(separador, 1)[0].strip()

        if izquierda.endswith("'") and izquierda[:-1] in self.no_terminales:
            self.no_terminales.add(izquierda)
            self.terminales.add('$')
            self.simbolo_inicial = izquierda

        for numero, linea in enumerate(lineas[2:], start=3):
            self.agregar_produccion(linea, numero)

        self.aumentado = self.simbolo_inicial if self.es_aumentada() else None

    def es_aumentada(self):

        if not self.producciones or not self.simbolo_inicial:
            return False

        inicial = self.simbolo_inicial
        if not inicial.endswith("'"):
            return False

        original = inicial[:-1]
        if original not in self.no_terminales:
            return False

        primera = self.producciones[0]
        if primera.izquierda != inicial:
            return False

        # S' debe tener una sola produccion
        if len(self.producciones_por_no_terminal.get(inicial, [])) != 1:
            return False

        # Lado derecho: S $  o  S
        if primera.derecha not in ([original, '$'], [original]):
            return False

        # S' no puede aparecer en ningun lado derecho
        for produccion in self.producciones:
            if inicial in produccion.derecha:
                return False

        return True

    def agregar_produccion(self, linea, numero):
        separador = '->' if '->' in linea else '→'

        if separador not in linea:
            raise ValueError(
                f"Error en la linea {numero}: falta '->'."
            )

        izquierda, derecha = linea.split(separador, 1)

        izquierda = izquierda.strip()
        derecha = derecha.strip()

        if izquierda not in self.no_terminales:
            raise ValueError(
                f"Error en la linea {numero}: "
                f"'{izquierda}' no es un no terminal."
            )

        if not derecha:
            raise ValueError(
                f"Error en la linea {numero}: "
                "lado derecho vacio."
            )

        for alt in derecha.split('|'):
            alt = alt.strip()

            if not alt:
                raise ValueError(
                    f"Error en la linea {numero}: "
                    "alternativa vacia junto a '|'."
                )

            simbolos = self._separar_simbolos(alt)

            for simbolo in simbolos:
                if (
                    simbolo not in self.no_terminales
                    and simbolo not in self.terminales
                    and simbolo != 'ε'
                ):
                    raise ValueError(
                        f"Error en la linea {numero}: "
                        f"'{simbolo}' no esta declarado."
                    )

            produccion = Produccion(izquierda, simbolos)

            self.producciones.append(produccion)

            if izquierda not in self.producciones_por_no_terminal:
                self.producciones_por_no_terminal[izquierda] = []

            self.producciones_por_no_terminal[izquierda].append(produccion)

    def _separar_simbolos(self, derecha):
        texto = derecha.strip()
        if not texto:
            return []

        if any(caracter.isspace() for caracter in texto):
            return texto.split()

        simbolos_declarados = self.no_terminales | self.terminales | {'ε'}
        simbolos_ordenados = sorted(
            simbolos_declarados,
            key=len,
            reverse=True,
        )

        simbolos = []
        posicion = 0
        while posicion < len(texto):
            for simbolo in simbolos_ordenados:
                if texto.startswith(simbolo, posicion):
                    simbolos.append(simbolo)
                    posicion += len(simbolo)
                    break
            else:
                raise ValueError(
                    f"Simbolo no declarado en la produccion: "
                    f"'{texto[posicion:]}'."
                )

        return simbolos