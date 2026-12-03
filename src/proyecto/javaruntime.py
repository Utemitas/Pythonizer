"""
Clases de ``java.io`` y compañía para los programas traducidos por Pythonizer.

El código Python generado conserva los nombres de Java (``new BufferedWriter(
new FileWriter("datos.txt", true))``); aquí cada uno se implementa sobre
``open()`` y, para la serialización de objetos, sobre ``pickle``.

Pythonizer copia este archivo junto a las traducciones que lo necesitan.
"""

import math
import os
import pickle
import sys
import traceback

__all__ = [
    "File", "FileReader", "FileWriter", "BufferedReader", "BufferedWriter",
    "PrintWriter", "Scanner", "LectorArchivo", "FileInputStream", "FileOutputStream",
    "ObjectInputStream", "ObjectOutputStream",
    "EOFException", "ClassNotFoundException",
    "RuntimeException", "ArithmeticException", "NullPointerException",
    "ArrayIndexOutOfBoundsException", "IndexOutOfBoundsException",
    "StringIndexOutOfBoundsException", "NumberFormatException",
    "IllegalArgumentException", "IllegalStateException", "ClassCastException",
    "UnsupportedOperationException", "IOException", "FileNotFoundException",
    "Integer", "Long", "Float", "Double", "Boolean", "printStackTrace",
    "javaTexto", "javaSuma",
    "javaDiv", "javaMod", "javaRestoDecimal", "javaEntero", "javaDecimal",
]


class EOFException(OSError, EOFError):
    pass


class ClassNotFoundException(Exception):
    pass


# las excepciones de Java con equivalente directo, para ``new`` y ``catch``
RuntimeException = IllegalStateException = RuntimeError
ArithmeticException = ArithmeticError
NullPointerException = AttributeError
ArrayIndexOutOfBoundsException = IndexError
IndexOutOfBoundsException = StringIndexOutOfBoundsException = IndexError
NumberFormatException = IllegalArgumentException = ValueError
ClassCastException = TypeError
UnsupportedOperationException = NotImplementedError
IOException = OSError
FileNotFoundException = FileNotFoundError


def _texto(valor):
    """El texto que escribiría Java para ``valor``."""
    if valor is None:
        return "null"
    if valor is True:
        return "true"
    if valor is False:
        return "false"
    if hasattr(valor, "toString"):
        return valor.toString()
    return str(valor)


def javaTexto(valor):
    """``valor`` como lo convierte Java al concatenarlo (``true``, ``null``)."""
    return _texto(valor)


def javaSuma(a, b):
    """El ``+`` de Java cuando al traducir no se conocen los tipos: concatena si
    alguno es texto (o ``null``) y suma en caso contrario."""
    if isinstance(a, str) or isinstance(b, str) or a is None or b is None:
        return _texto(a) + _texto(b)
    return a + b


def _numero(valor):
    """Un ``char`` cuenta como su código."""
    return ord(valor) if isinstance(valor, str) and len(valor) == 1 else valor


def javaDiv(a, b):
    """El ``/`` de Java: entre enteros descarta los decimales (hacia cero)."""
    a, b = _numero(a), _numero(b)
    if isinstance(a, int) and isinstance(b, int):
        if b == 0:
            raise ZeroDivisionError("/ by zero")
        cociente = abs(a) // abs(b)
        return cociente if (a < 0) == (b < 0) else -cociente
    if b == 0:                              # entre decimales Java no falla
        return math.nan if a == 0 else math.copysign(math.inf, a) * math.copysign(1, b)
    return a / b


def javaMod(a, b):
    """El ``%`` de Java: el resto lleva el signo del dividendo."""
    a, b = _numero(a), _numero(b)
    if isinstance(a, int) and isinstance(b, int):
        if b == 0:
            raise ZeroDivisionError("/ by zero")
        resto = abs(a) % abs(b)
        return resto if a >= 0 else -resto
    return javaRestoDecimal(a, b)


def javaRestoDecimal(a, b):
    """El ``%`` de Java cuando alguno es decimal."""
    a, b = _numero(a), _numero(b)
    if b == 0 or math.isinf(a):
        return math.nan
    return math.fmod(a, b)


def javaEntero(valor):
    """``(int) valor``: descarta los decimales."""
    valor = _numero(valor)
    if isinstance(valor, float):
        if math.isnan(valor):
            return 0
        if math.isinf(valor):
            return 2147483647 if valor > 0 else -2147483648
    return int(valor)


def javaDecimal(valor):
    """``valor`` guardado en un ``double``."""
    return None if valor is None else float(_numero(valor))


class _Cerrable:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
        return False


class File:
    def __init__(self, ruta, hijo=None):
        ruta = os.fspath(ruta)
        self.ruta = ruta if hijo is None else os.path.join(ruta, os.fspath(hijo))

    def __fspath__(self):
        return self.ruta

    def __str__(self):
        return self.ruta

    def exists(self):
        return os.path.exists(self.ruta)

    def isFile(self):
        return os.path.isfile(self.ruta)

    def isDirectory(self):
        return os.path.isdir(self.ruta)

    def getName(self):
        return os.path.basename(self.ruta)

    def getPath(self):
        return self.ruta

    def getAbsolutePath(self):
        return os.path.abspath(self.ruta)

    def length(self):
        return os.path.getsize(self.ruta) if os.path.isfile(self.ruta) else 0

    def createNewFile(self):
        try:
            open(self.ruta, "x").close()
        except FileExistsError:
            return False
        return True

    def mkdir(self):
        try:
            os.mkdir(self.ruta)
        except OSError:
            return False
        return True

    def mkdirs(self):
        if os.path.isdir(self.ruta):
            return False
        os.makedirs(self.ruta, exist_ok=True)
        return True

    def delete(self):
        try:
            if os.path.isdir(self.ruta):
                os.rmdir(self.ruta)
            else:
                os.remove(self.ruta)
        except OSError:
            return False
        return True

    def listFiles(self):
        if not os.path.isdir(self.ruta):
            return None
        return [File(self.ruta, nombre) for nombre in sorted(os.listdir(self.ruta))]


# ---------------------------------------------------------------- texto

class FileWriter(_Cerrable):
    def __init__(self, destino, agregar=False):
        self._f = open(os.fspath(destino), "a" if agregar else "w", encoding="utf-8")

    def write(self, dato):
        self._f.write(chr(dato) if isinstance(dato, int) else str(dato))

    def append(self, dato):
        self.write(dato)
        return self

    def flush(self):
        self._f.flush()

    def close(self):
        self._f.close()


class BufferedWriter(_Cerrable):
    def __init__(self, destino, tam=0):
        self._destino = destino

    def write(self, dato):
        self._destino.write(dato)

    def append(self, dato):
        self.write(dato)
        return self

    def newLine(self):
        self._destino.write("\n")

    def flush(self):
        self._destino.flush()

    def close(self):
        self._destino.close()


class PrintWriter(BufferedWriter):
    def __init__(self, destino, autoflush=False):
        if isinstance(destino, (str, File)):
            destino = FileWriter(destino)
        super().__init__(destino)
        self._autoflush = autoflush

    def print(self, dato):
        self._destino.write(_texto(dato))

    def println(self, dato=""):
        self._destino.write(_texto(dato) + "\n")
        if self._autoflush:
            self.flush()

    def printf(self, formato, *argumentos):
        formato = formato.replace("%n", "\n")
        self._destino.write(formato % argumentos if argumentos else formato)

    def write(self, dato):
        self._destino.write(dato)


class FileReader(_Cerrable):
    def __init__(self, origen):
        self._f = open(os.fspath(origen), "r", encoding="utf-8")

    def read(self):
        caracter = self._f.read(1)
        return ord(caracter) if caracter else -1

    def readline(self):
        return self._f.readline()

    def close(self):
        self._f.close()


class BufferedReader(_Cerrable):
    def __init__(self, origen, tam=0):
        self._origen = origen

    def readLine(self):
        linea = self._origen.readline()
        if not linea:
            return None
        return linea[:-1] if linea.endswith("\n") else linea

    def read(self):
        return self._origen.read()

    def close(self):
        if self._origen is not sys.stdin:
            self._origen.close()


class LectorArchivo(_Cerrable):
    """``java.util.Scanner`` sobre un archivo (o cualquier flujo de texto)."""

    def __init__(self, origen):
        if isinstance(origen, File):
            origen = open(os.fspath(origen), "r", encoding="utf-8")
        elif isinstance(origen, str):
            import io
            origen = io.StringIO(origen)
        self._f = origen
        self._pendiente = ""

    def _llenar(self):
        """Deja en el búfer algo que no sea solo espacio; False al terminar."""
        while not self._pendiente.strip():
            linea = self._f.readline()
            if not linea:
                return False
            self._pendiente += linea
        return True

    def hasNextLine(self):
        if not self._pendiente:
            self._pendiente = self._f.readline()
        return bool(self._pendiente)

    def siguienteLinea(self):
        if not self.hasNextLine():
            raise EOFException("No quedan líneas por leer")
        linea, salto, resto = self._pendiente.partition("\n")
        self._pendiente = resto
        return linea

    def hasNext(self):
        return self._llenar()

    def _mirar(self):
        return self._pendiente.split(None, 1)[0] if self._llenar() else None

    def siguiente(self):
        palabra = self._mirar()
        if palabra is None:
            raise EOFException("No quedan datos por leer")
        self._pendiente = self._pendiente.lstrip()[len(palabra):]
        return palabra

    def _es(self, conversion):
        palabra = self._mirar()
        if palabra is None:
            return False
        try:
            conversion(palabra)
        except ValueError:
            return False
        return True

    def hasNextInt(self):
        return self._es(int)

    def hasNextDouble(self):
        return self._es(float)

    def siguienteEntero(self):
        return int(self.siguiente())

    def siguienteDecimal(self):
        return float(self.siguiente())

    def siguienteBooleano(self):
        return self.siguiente().lower() == "true"

    def close(self):
        if self._f is not sys.stdin:
            self._f.close()


Scanner = LectorArchivo


# ---------------------------------------------------------------- objetos

class FileOutputStream(_Cerrable):
    def __init__(self, destino, agregar=False):
        self.archivo = open(os.fspath(destino), "ab" if agregar else "wb")

    def flush(self):
        self.archivo.flush()

    def close(self):
        self.archivo.close()


class FileInputStream(_Cerrable):
    def __init__(self, origen):
        self.archivo = open(os.fspath(origen), "rb")

    def close(self):
        self.archivo.close()


class ObjectOutputStream(_Cerrable):
    def __init__(self, destino):
        self._destino = destino

    def writeObject(self, objeto):
        try:
            pickle.dump(objeto, self._destino.archivo)
        except (pickle.PicklingError, TypeError) as error:
            raise OSError(f"El objeto no se puede serializar: {error}") from error

    writeInt = writeDouble = writeBoolean = writeUTF = writeLong = writeObject

    def flush(self):
        self._destino.flush()

    def close(self):
        self._destino.close()


class ObjectInputStream(_Cerrable):
    """Lee lo escrito por ``ObjectOutputStream``.

    Usa ``pickle``: abre solo archivos que hayan generado tus propios programas.
    """

    def __init__(self, origen):
        self._origen = origen

    def readObject(self):
        try:
            return pickle.load(self._origen.archivo)
        except EOFError as error:
            raise EOFException("Fin del archivo") from error
        except (pickle.UnpicklingError, AttributeError, ImportError) as error:
            raise ClassNotFoundException(str(error)) from error

    readInt = readDouble = readBoolean = readUTF = readLong = readObject

    def close(self):
        self._origen.close()


# ---------------------------------------------------------------- envoltorios

class Integer:
    MAX_VALUE = 2147483647
    MIN_VALUE = -2147483648

    @staticmethod
    def parseInt(texto, base=10):
        return int(texto, base)

    valueOf = parseInt


class Long(Integer):
    MAX_VALUE = 9223372036854775807
    MIN_VALUE = -9223372036854775808
    parseLong = Integer.parseInt


class Double:
    @staticmethod
    def parseDouble(texto):
        return float(texto)

    valueOf = parseDouble


class Float(Double):
    parseFloat = Double.parseDouble


class Boolean:
    @staticmethod
    def parseBoolean(texto):
        return str(texto).lower() == "true"

    valueOf = parseBoolean


def printStackTrace(error):
    traceback.print_exception(type(error), error, error.__traceback__)
