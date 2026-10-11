from .produccion import Produccion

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
        if lineas[2].split()[0] == self.simbolo_inicial + "'":
            self.aumentado = lineas[2].split()[0]               #Obtener simbolo G aumentada
        for numero, linea in enumerate(lineas[2:], start=3):
            self.agregar_produccion(linea, numero)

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
