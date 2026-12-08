from typing import Optional

class TablaPalabrasReservadas:
    def __init__(self):
        self._palabrasReservadas = {
            "abstract", "args", "assert", "boolean", "break", "byte", "case",
            "catch", "char", "class", "const", "continue", "default",
            "do", "double", "else", "enum", "extends", "final",
            "finally", "float", "for", "goto", "if", "implements",
            "import", "instanceof", "int", "interface", "long",
            "native", "new", "out","package", "print","println","private", "protected",
            "public", "return", "short", "static", "strictfp",
            "String", "super", "switch", "synchronized","System", "this", "throw",
            "throws", "transient", "try", "void", "volatile",
            "while", "var", "yield",
            "true", "false", "null",
            "record", "sealed", "permits", "non-sealed",
            "module", "requires", "exports", "opens",
            "provides", "uses", "with", "to",
            "transitive", "open" ,"System" ,"in", "printf", "print",
            "Scanner", "next", "nextLine", "nextInt", "nextLong", "nextShort", "nextByte", 
            "nextFloat", "nextDouble", "nextBoolean", "nextBigInteger", "nextBigDecimal"


        }

    def esPalabraReservada(self, lexema: str) -> bool:
        return lexema in self._palabrasReservadas

    def obtenerToken(self, lexema: str) -> Optional[str]:
        return lexema if self.esPalabraReservada(lexema) else None
