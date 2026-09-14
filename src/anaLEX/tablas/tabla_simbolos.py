from typing import Optional

class TablaSimbolos:
    def __init__(self):
        self._simbolos = {}

    def registrar_simbolo(self, lexema: str, linea: Optional[int] = None, columna: Optional[int] = None):
        if lexema not in self._simbolos:
            self._simbolos[lexema] = {
                "primera_linea": linea,
                "primera_columna": columna,
                "apariciones": []
            }
        if linea is not None:
            self._simbolos[lexema]["apariciones"].append((linea, columna))

    def existe(self, lexema: str) -> bool:
        return lexema in self._simbolos

    def obtener_info(self, lexema: str) -> Optional[dict]:
        return self._simbolos.get(lexema)

    def contar_apariciones(self, lexema: str) -> int:
        info = self._simbolos.get(lexema)
        return len(info["apariciones"]) if info else 0

    def obtener_simbolos(self) -> list:
        return sorted(self._simbolos.keys())

    def total_simbolos(self) -> int:
        return len(self._simbolos)

    def __repr__(self):
        return f"TablaSimbolos({self.total_simbolos()} símbolos: {self.obtener_simbolos()})"