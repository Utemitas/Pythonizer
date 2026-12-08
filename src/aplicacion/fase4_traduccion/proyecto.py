"""
Traducción de un programa Java repartido en varios archivos.

A partir del archivo analizado se siguen las clases que usa (mismo paquete,
``import`` simple o ``paquete.*``), igual que hace ``javac``; solo se leen las
carpetas de los paquetes implicados. Cada archivo se traduce con el backend
elegido y se convierte en un módulo de Python con sus ``import``, conservando
el árbol de carpetas de los paquetes.
"""

import os
import re
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from dominio.fase4_traduccion.preparacion import preparador
from dominio.fase4_traduccion.preparacion.esquema import Archivo, Clase, es_nombre
from dominio.fase4_traduccion.generacion.nativo import TIPOS_JAVA, a_nativo
from dominio.fase4_traduccion.tipos.tipos import Tipos

_PAQUETES_JAVA = ("java.", "javax.")
_CADENAS = re.compile(r"""'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*\"""")
_ARRANQUE = re.compile(r'\n*^if __name__ == "__main__":\n(?:[ \t]+[^\n]*\n?)+\s*\Z', re.M)


@dataclass
class ErrorProyecto:
    ruta: str
    linea: int
    columna: int
    mensaje: str

    def __str__(self):
        donde = os.path.basename(self.ruta)
        if self.linea:
            donde += f":{self.linea}:{self.columna}"
        return f"{donde}  {self.mensaje}"


@dataclass
class Traduccion:
    """Lo que devuelve un backend al traducir un archivo."""
    aceptada: bool
    python: str = ""
    errores: List[Tuple[int, int, str]] = field(default_factory=list)


@dataclass
class Salida:
    archivos: Dict[str, str]          # ruta relativa -> contenido
    principal: str                    # ruta relativa del módulo analizado
    es_proyecto: bool
    carpeta: str = ""                 # nombre de la carpeta de salida de un proyecto


class Proyecto:
    def __init__(self, ruta: str, leer: Callable[[str], str],
                 normalizar: Callable[[str], str] = lambda nombre: nombre):
        """``leer`` entrega el texto de un archivo (con los cambios sin guardar
        del editor) y ``normalizar`` reproduce cómo renombra identificadores el
        backend."""
        self.entrada = os.path.abspath(ruta)
        self._leer = leer
        self.normalizar = lambda nombre: normalizar(preparador.nombre_valido(nombre))
        self.errores: List[ErrorProyecto] = []
        self.avisos: List[str] = []
        self._cache: Dict[str, Optional[Archivo]] = {}
        self._indices: Dict[str, Dict[str, Tuple[Archivo, Clase]]] = {}
        self.archivos: Dict[str, Archivo] = {}
        self._analisis: Optional[Tipos] = None

        principal = self._archivo(self.entrada)
        if principal is None:
            raise OSError(f"No se pudo leer {self.entrada}")
        self.principal = principal
        self.raiz = self._buscar_raiz(principal)
        self._seguir_dependencias()
        self._revisar_sobrecargas()

    # ------------------------------------------------------------ carga
    def _archivo(self, ruta: str) -> Optional[Archivo]:
        if ruta not in self._cache:
            try:
                self._cache[ruta] = Archivo(ruta, self._leer(ruta))
            except (OSError, UnicodeError):
                self._cache[ruta] = None
        return self._cache[ruta]

    def _buscar_raiz(self, archivo: Archivo) -> str:
        carpeta = os.path.dirname(archivo.ruta)
        if not archivo.paquete:
            return carpeta
        partes = archivo.paquete.split(".")
        raiz = carpeta
        for parte in reversed(partes):
            if os.path.basename(raiz) != parte:
                self.avisos.append(
                    f"El paquete '{archivo.paquete}' no coincide con la carpeta de "
                    f"{os.path.basename(archivo.ruta)}.")
                return carpeta
            raiz = os.path.dirname(raiz)
        return raiz

    def _carpeta_de(self, paquete: str) -> str:
        return os.path.join(self.raiz, *paquete.split(".")) if paquete else self.raiz

    def _indice(self, carpeta: str) -> Dict[str, Tuple[Archivo, Clase]]:
        """Clases declaradas en los .java de una carpeta (sin subcarpetas)."""
        if carpeta not in self._indices:
            indice = {}
            try:
                nombres = sorted(os.listdir(carpeta))
            except OSError:
                nombres = []
            rutas = [os.path.join(carpeta, n) for n in nombres if n.endswith(".java")]
            if os.path.dirname(self.entrada) == carpeta and self.entrada not in rutas:
                rutas.append(self.entrada)
            for ruta in rutas:
                archivo = self._archivo(ruta)
                if archivo is None:
                    continue
                propio = os.path.splitext(os.path.basename(ruta))[0]
                for clase in archivo.clases:
                    # manda el archivo que se llama como la clase
                    if clase.nombre not in indice or clase.nombre == propio:
                        indice[clase.nombre] = (archivo, clase)
            self._indices[carpeta] = indice
        return self._indices[carpeta]

    def resolver(self, nombre: str, archivo: Archivo) -> Optional[Tuple[Archivo, Clase]]:
        """La clase a la que se refiere ``nombre`` dentro de ``archivo``."""
        for clase in archivo.clases:
            if clase.nombre == nombre:
                return archivo, clase
        for imp in archivo.importaciones:
            if imp.comodin or imp.estatica or imp.nombre.startswith(_PAQUETES_JAVA):
                continue
            paquete, _, clase = imp.nombre.rpartition(".")
            if clase == nombre:
                return self._indice(self._carpeta_de(paquete)).get(nombre)
        hallada = self._indice(os.path.dirname(archivo.ruta)).get(nombre)
        if hallada:
            return hallada
        for imp in archivo.importaciones:
            if imp.comodin and not imp.estatica and not imp.nombre.startswith(_PAQUETES_JAVA):
                hallada = self._indice(self._carpeta_de(imp.nombre)).get(nombre)
                if hallada:
                    return hallada
        return None

    def _clase_importada_estatica(self, imp, archivo) -> Optional[Tuple[Archivo, Clase]]:
        ruta = imp.nombre if imp.comodin else imp.nombre.rpartition(".")[0]
        paquete, _, nombre = ruta.rpartition(".")
        return (self._indice(self._carpeta_de(paquete)).get(nombre)
                or self.resolver(nombre, archivo))

    def _importadas(self, archivo: Archivo) -> List[Archivo]:
        """Archivos que exigen los ``import``; anota los que no existen."""
        encontrados = []
        for imp in archivo.importaciones:
            if imp.nombre.startswith(_PAQUETES_JAVA):
                continue
            if imp.estatica:
                hallada = self._clase_importada_estatica(imp, archivo)
            elif imp.comodin:
                if os.path.isdir(self._carpeta_de(imp.nombre)):
                    continue
                hallada = None
            else:
                paquete, _, nombre = imp.nombre.rpartition(".")
                hallada = self._indice(self._carpeta_de(paquete)).get(nombre)
            if hallada:
                encontrados.append(hallada[0])
            else:
                self.errores.append(ErrorProyecto(
                    archivo.ruta, imp.linea, imp.columna,
                    f"No se encontró '{imp.nombre}' a partir de {self.raiz}"))
        return encontrados

    def _seguir_dependencias(self) -> None:
        pendientes = [self.principal]
        while pendientes:
            archivo = pendientes.pop(0)
            if archivo.ruta in self.archivos:
                continue
            self.archivos[archivo.ruta] = archivo
            pendientes += self._importadas(archivo)
            vistos = set()
            for i, token in enumerate(archivo.tokens):
                if not es_nombre(token) or archivo.tipo(i - 1) == "." or token.lexema in vistos:
                    continue
                vistos.add(token.lexema)
                hallada = self.resolver(token.lexema, archivo)
                if hallada and hallada[0] is not archivo:
                    pendientes.append(hallada[0])

    def _revisar_sobrecargas(self) -> None:
        for archivo in self.archivos.values():
            for clase in archivo.clases:
                nombres = [m.nombre for m in clase.metodos]
                for nombre in dict.fromkeys(n for n in nombres if nombres.count(n) > 1):
                    cual = "El constructor" if nombre == clase.nombre else f"El método '{nombre}'"
                    self.avisos.append(
                        f"{cual} de {clase.nombre} está sobrecargado: Python solo "
                        "conserva la última definición.")

    # ------------------------------------------------------------ consulta
    @property
    def es_proyecto(self) -> bool:
        return (len(self.archivos) > 1 or bool(self.principal.paquete)
                or any(not i.nombre.startswith(_PAQUETES_JAVA)
                       for i in self.principal.importaciones))

    @property
    def tipos(self) -> Tuple[str, ...]:
        """Nombres de todas las clases implicadas."""
        return tuple(dict.fromkeys(c.nombre for a in self.archivos.values() for c in a.clases))

    def fuente_revision(self, ruta: str) -> str:
        """La fuente que se analiza: misma posición de cada token que el original."""
        archivo = self.archivos[os.path.abspath(ruta)]
        return preparador.aplicar(archivo.fuente, preparador.casts_y_anotaciones(
            archivo, set(self.tipos) | TIPOS_JAVA))

    def _miembros(self, archivo: Archivo, clase: Clase):
        """Campos y métodos visibles sin calificar: propios, heredados e
        importados con ``import static``."""
        campos, metodos = {}, {}
        actual, origen, vistas = clase, archivo, set()
        while actual is not None and id(actual) not in vistas:
            vistas.add(id(actual))
            for campo in actual.campos.values():
                campos.setdefault(campo.nombre, (campo.estatico, actual.nombre))
            for metodo in actual.metodos:
                if not metodo.constructor:
                    metodos.setdefault(metodo.nombre, (metodo.estatico, actual.nombre))
            hallada = self.resolver(actual.base, origen) if actual.base else None
            origen, actual = hallada if hallada else (origen, None)
        for imp in archivo.importaciones:
            if not imp.estatica or imp.nombre.startswith(_PAQUETES_JAVA):
                continue
            hallada = self._clase_importada_estatica(imp, archivo)
            if not hallada:
                continue
            otra = hallada[1]
            solo = None if imp.comodin else imp.nombre.rpartition(".")[2]
            for campo in otra.campos.values():
                if campo.estatico and solo in (None, campo.nombre):
                    campos.setdefault(campo.nombre, (True, otra.nombre))
            for metodo in otra.metodos:
                if metodo.estatico and solo in (None, metodo.nombre):
                    metodos.setdefault(metodo.nombre, (True, otra.nombre))
        return campos, metodos

    def fuente_traduccion(self, ruta: str) -> str:
        """La fuente de la que sale el Python: con los miembros calificados y
        las operaciones que dependen de los tipos de Java marcadas."""
        archivo = self.archivos[os.path.abspath(ruta)]
        ediciones = preparador.casts_y_anotaciones(archivo, set(self.tipos) | TIPOS_JAVA)
        ediciones += preparador.escaneres(archivo)
        borrados = [(i, f) for i, f, texto in ediciones if not texto.strip()]
        for clase in archivo.clases:
            ediciones += [
                e for e in preparador.calificar(archivo, clase, *self._miembros(archivo, clase))
                if not any(i <= e[0] < f for i, f in borrados)
            ]
        return self._con_tipos(ruta, preparador.aplicar(archivo.fuente, ediciones))

    def _con_tipos(self, ruta: str, fuente: str) -> str:
        if self._analisis is None:
            self._analisis = Tipos(
                (self.fuente_revision(r) for r in self.archivos),
                preparador.familia_escaner(self.archivos.values()))
        try:
            reescrita = self._analisis.reescribir(fuente)
        except SyntaxError:
            reescrita = fuente
            self._analisis.avisos.append(
                f"No se pudieron comprobar los tipos de {os.path.basename(ruta)}: "
                "sus operaciones pueden no dar lo mismo que en Java.")
        self.avisos += [a for a in self._analisis.avisos if a not in self.avisos]
        return preparador.palabras_de_python(reescrita)

    # ------------------------------------------------------------ generación
    def generar(self, traducir: Callable[[str, Tuple[str, ...]], Traduccion]) -> Optional[Salida]:
        """Traduce todos los archivos; ``None`` si alguno tiene errores (quedan
        en ``self.errores``). El archivo analizado debe haberse revisado antes."""
        traducciones = {}
        for ruta in self.archivos:
            if ruta != self.entrada:
                revision = traducir(self.fuente_revision(ruta), self.tipos)
                if not revision.aceptada:
                    self._anotar(ruta, revision)
                    continue
            resultado = traducir(self.fuente_traduccion(ruta), self.tipos)
            if not resultado.aceptada or not resultado.python:
                self._anotar(ruta, resultado, "al traducir los miembros de la clase: ")
                continue
            traducciones[ruta] = resultado.python
        if self.errores:
            return None
        return self._ensamblar(traducciones)

    def _anotar(self, ruta: str, resultado: Traduccion, prefijo: str = "") -> None:
        for linea, columna, mensaje in resultado.errores or [(0, 0, "no se pudo traducir")]:
            self.errores.append(ErrorProyecto(ruta, linea, columna, prefijo + mensaje))

    def _modulo(self, ruta: str) -> List[str]:
        relativa = os.path.relpath(os.path.splitext(ruta)[0], self.raiz)
        partes = relativa.split(os.sep)
        partes[-1] = self.normalizar(partes[-1])
        return partes

    def _ensamblar(self, traducciones: Dict[str, str]) -> Optional[Salida]:
        proyecto = self.es_proyecto
        archivos: Dict[str, str] = {}
        principal = ""
        for ruta, python in traducciones.items():
            try:
                texto = self._modulo_python(ruta, python, proyecto)
            except SyntaxError as error:
                self.errores.append(ErrorProyecto(
                    ruta, 0, 0, f"el Python generado no es válido: {error}"))
                continue
            if proyecto:
                partes = self._modulo(ruta)
                relativa = "/".join(partes) + ".py"
                for n in range(1, len(partes)):
                    archivos.setdefault("/".join(partes[:n]) + "/__init__.py", "")
            else:
                relativa = os.path.splitext(os.path.basename(ruta))[0] + "_resultado.py"
            archivos[relativa] = texto
            if ruta == self.entrada:
                principal = relativa
        if self.errores:
            return None
        nombre = os.path.basename(self.raiz) or "proyecto"
        return Salida(archivos, principal, proyecto, nombre if proyecto else "")

    def _importar_ancestros(self, clase: Clase, archivo: Archivo, destino: str) -> List[str]:
        """Los ``import`` de las superclases de ``clase`` que viven en otros
        módulos, de la más general a la más cercana."""
        lineas, vistas = [], {id(clase)}
        while clase.base:
            hallada = self.resolver(clase.base, archivo)
            if not hallada or id(hallada[1]) in vistas or hallada[0].ruta == destino:
                break
            archivo, clase = hallada
            vistas.add(id(clase))
            modulo = ".".join(self._modulo(archivo.ruta))
            lineas.insert(0, f"from {modulo} import {self.normalizar(clase.nombre)}")
        return lineas

    def _modulo_python(self, ruta: str, python: str, proyecto: bool) -> str:
        archivo = self.archivos[ruta]
        arranque = _ARRANQUE.search(python)
        guardia = arranque.group(0).strip("\n") if arranque else ""
        cuerpo = python[:arranque.start()] if arranque else python
        cuerpo = re.sub(r"\A\s*import sys\n", "", cuerpo).strip("\n")
        for clase in archivo.clases:
            cuerpo = _inicializar_en_constructor(cuerpo, clase, self.normalizar)
        cuerpo, modulos = a_nativo(cuerpo, {self.normalizar(n) for n in self.tipos})

        codigo = _CADENAS.sub("''", cuerpo)
        propias = {self.normalizar(c.nombre) for c in archivo.clases}

        def usa(nombre):
            return re.search(rf"(?<![\w.]){re.escape(nombre)}\b", codigo) is not None

        arriba, abajo = [], []
        if proyecto:
            bases = {self.normalizar(c.base) for c in archivo.clases if c.base}
            estaticos = "\n".join(
                linea for linea in codigo.splitlines()
                if re.match(r"    (?!def |class |pass\b|@)\S", linea))
            for otra_ruta, otro in self.archivos.items():
                if otra_ruta == ruta:
                    continue
                modulo = ".".join(self._modulo(otra_ruta))
                for clase in otro.clases:
                    nombre = self.normalizar(clase.nombre)
                    if nombre in propias or not usa(nombre):
                        continue
                    hallada = self.resolver(clase.nombre, archivo)
                    if hallada and hallada[0] is not otro:
                        continue          # otra clase con el mismo nombre
                    linea = f"from {modulo} import {nombre}"
                    temprano = nombre in bases or re.search(rf"\b{re.escape(nombre)}\b", estaticos)
                    destino = arriba if temprano else abajo
                    # la superclase se carga antes: si ella usa a la subclase,
                    # importar primero la subclase cerraría un ciclo a medias
                    destino += self._importar_ancestros(clase, otro, ruta)
                    destino.append(linea)
        arriba = list(dict.fromkeys(arriba))
        abajo = [linea for linea in dict.fromkeys(abajo) if linea not in arriba]

        partes = self._modulo(ruta)
        if guardia and "sys" not in modulos:
            modulos.append("sys")
        cabecera = []
        if proyecto and guardia and len(partes) > 1:
            raiz = "os.path.abspath(__file__)"
            for _ in partes:
                raiz = f"os.path.dirname({raiz})"
            modulos.append("os")
            cabecera.append(f'if __name__ == "__main__":\n    sys.path.insert(0, {raiz})')
        if modulos:
            cabecera.insert(0, "\n".join(f"import {m}" for m in sorted(modulos)))
        if arriba:
            cabecera.append("\n".join(arriba))

        bloques = ["\n\n".join(cabecera)] if cabecera else []
        bloques.append(cuerpo)
        if proyecto and guardia:
            # si otro módulo importa a este mientras es el programa principal,
            # debe recibir estas mismas clases y no una segunda copia
            bloques.append('if __name__ == "__main__":\n'
                           f'    sys.modules.setdefault("{".".join(partes)}", sys.modules[__name__])')
        if abajo:
            bloques.append("# al final para permitir que las clases se usen entre sí\n"
                           + "\n".join(abajo))
        if guardia:
            bloques.append(guardia)
        return "\n\n".join(bloques) + "\n"


_OMISION = {
    "byte": "0", "short": "0", "int": "0", "long": "0",
    "float": "0.0", "double": "0.0", "boolean": "False", "char": "'\\0'",
}


def _inicializar_en_constructor(python: str, clase: Clase,
                                normalizar: Callable[[str], str]) -> str:
    """Los campos de instancia se crean en ``__init__``: como atributos de clase
    los compartirían todos los objetos y la serialización no los guardaría."""
    nombre = normalizar(clase.nombre)
    lineas = python.split("\n")
    inicio = next((i for i, l in enumerate(lineas)
                   if re.match(rf"class {re.escape(nombre)}\b", l)), None)
    if inicio is None:
        return python
    fin = inicio + 1
    while fin < len(lineas) and (not lineas[fin].strip() or lineas[fin].startswith(" ")):
        fin += 1

    campos = {normalizar(c.nombre): c for c in clase.campos.values()}
    valores, cuerpo = [], []
    for linea in lineas[inicio + 1:fin]:
        hallado = re.match(r"    (\w+) = (.*)$", linea)
        campo = campos.get(hallado.group(1)) if hallado else None
        if campo is None:
            cuerpo.append(linea)
            continue
        nombre_campo, valor = hallado.group(1), hallado.group(2)
        if campo.inicial is None:         # el valor por omisión que daría Java
            valor = _OMISION.get(campo.tipo, valor)
        if campo.estatico:
            cuerpo.append(f"    {nombre_campo} = {valor}")
        else:
            valores.append(f"        self.{nombre_campo} = {valor}")

    hereda = lineas[inicio].rstrip().endswith("):")
    constructor = next((i for i, l in enumerate(cuerpo)
                        if re.match(r"    def __init__\(self\b", l)), None)
    if constructor is None:
        if valores:
            previo = ["        super().__init__()"] if hereda else []
            cuerpo = ["    def __init__(self):", *previo, *valores, ""] + cuerpo
    else:
        k = constructor + 1
        while k < len(cuerpo) and not cuerpo[k].strip():
            k += 1
        if k < len(cuerpo) and cuerpo[k].strip().startswith("super().__init__("):
            cuerpo[k + 1:k + 1] = valores
        else:
            previo = ["        super().__init__()"] if hereda else []
            cuerpo[constructor + 1:constructor + 1] = previo + valores

    if not any(l.strip() for l in cuerpo):
        cuerpo = ["    pass"]
    while cuerpo and not cuerpo[-1].strip():
        cuerpo.pop()
    resto = lineas[fin:]
    return "\n".join(lineas[:inicio + 1] + cuerpo + ([""] if resto else []) + resto)


def rutas_destino(salida: Salida, destino: str) -> Dict[str, str]:
    """Dónde quedaría cada archivo de la salida al guardarla en ``destino``."""
    base = os.path.join(destino, salida.carpeta) if salida.es_proyecto else destino
    return {relativa: os.path.normpath(os.path.join(base, *relativa.split("/")))
            for relativa in salida.archivos}


def escribir(salida: Salida, destino: str) -> str:
    """Guarda la salida bajo ``destino`` y devuelve la ruta del módulo principal."""
    rutas = rutas_destino(salida, destino)
    for relativa, ruta in rutas.items():
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(salida.archivos[relativa])
    return rutas[salida.principal]
