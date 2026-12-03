# CLAUDE.md — Pythonizer

Transpilador de un subconjunto de Java a Python, con interfaz PyQt6. Proyecto escolar de
compiladores de Esteban.

## Ejecutar y probar
- App: `cd src && ../.venv/bin/python main.py` (PyQt6 solo está en `.venv`).
- Proyecto multiarchivo en ambos backends: `python tests/Proyecto_Paquetes/probar.py`
  (necesita `bison`, `flex` y `gcc`).
- Pruebas de interfaz sin pantalla: `QT_QPA_PLATFORM=offscreen` y un `XDG_CONFIG_HOME`
  temporal, para no tocar los ajustes reales.

## Dos backends Java → Python (cada cambio de lenguaje va en los dos)
- LR propio: `src/anaSINanaSEM/Gramatica Java/{GramaticaJava,AccionesJava}.txt` y
  `anaSem/traduccion_java.py`. La tabla SLR tiene conflictos conocidos que se resuelven
  por desplazamiento (el primero que se escribe gana); revisarlos tras tocar la gramática.
- Bison: `src/anaFlexBison/{lexer.l,parser_semantico.y}`. Las clases de otros archivos
  llegan al léxico por `tipos.txt` en la carpeta temporal del análisis.

## Capa de proyecto (`src/proyecto/`)
- `esquema.py`: paquete, imports, clases y miembros, a partir de los tokens del AFD.
- `preparador.py`: reescrituras Java → Java. Una fuente "de revisión" conserva líneas y
  columnas (errores y tablas); otra califica `this.`/`Clase.` y genera el Python.
- `proyecto.py`: sigue dependencias como `javac`, traduce y arma módulos y carpetas.
- `javaruntime.py`: `java.io` sobre `open()` y serialización sobre `pickle`; se copia
  junto a la salida. Sus métodos no llevan `_` (el backend LR los borra de los nombres).

## Estado al 2026-12-03 (rama `zoom-paquetes-persistencia`, sin push ni merge)
Hecho:
- Zoom del editor: Ctrl `+` / `-` / `0` y Ctrl + ruedita; se recuerda.
- Sesión persistente: ventana, divisor, explorador, pestañas, cursor y última tarea.
  Al salir pregunta por los cambios sin guardar.
- Paquetes, `import` (también `*` y `static`), clases en otros archivos, herencia,
  `super`, `throws`/`throw`, try-with-resources, multi-catch.
- Persistencia Java: lectura/escritura de archivos, `Scanner` de archivo y serialización.

Verificado: el ejemplo `tests/Proyecto_Paquetes` corre con la salida esperada en ambos
backends; los tests previos que traducían se comportan igual al ejecutarse; zoom, sesión
y ventanas de resultados probados solo sin pantalla.

## Siguiente (pendiente)
1. Revisión final del diff (quedó sin hacer).
2. Probar a mano en el escritorio: Ctrl + `+` con el teclado real, Ctrl + scroll con el
   touchpad, restauración de la sesión y los dos analizadores semánticos.
3. Cambio de comportamiento en LR a revisar: `println` ya no parte las sumas en
   argumentos. La concatenación se convierte con `str()` solo si algún operando es
   claramente texto; `println(nombre + edad)` entre dos variables (String e int) ahora
   da `TypeError`.
4. `anaFlexBison/parser.y` (sintáctico con Bison) aún no acepta `package`, `import` ni
   las demás construcciones nuevas.
5. Sin soporte: genéricos y colecciones (`ArrayList`), interfaces propias, `enum`,
   sobrecarga (solo se avisa), nombres calificados (`modelo.Persona p`) e identificadores
   que son palabras reservadas de Python (`global`, `lambda`…).
6. Errores previos, no corregidos: Bison genera Python con `NameError` (`random`,
   `Object`) en `Analizador_Sintactico_Final/test3–5`; Bison marca como redeclarada una
   variable repetida en dos bloques del mismo método; `System.out.print` agrega salto de
   línea; `_open_tabs` de `main_window.py` queda desfasado al reordenar pestañas.
7. Caso límite: una clase base que además use a su subclase puede fallar al importar,
   según qué módulo se cargue primero.
8. `README.md` no se actualizó.
