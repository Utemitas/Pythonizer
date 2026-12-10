<div align="center">

# 🐍 Pythonizer

**Compilador-traductor de Java a Python, con una interfaz gráfica que muestra cada fase del proceso.**

![Python](https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-6.7.1-41CD52?logo=qt&logoColor=white)
![Flex & Bison](https://img.shields.io/badge/Flex%20%26%20Bison-GNU-A42E2B?logo=gnu&logoColor=white)
![Plataformas](https://img.shields.io/badge/Linux%20%7C%20Windows-soportado-informational)

*Universidad Tecnológica de la Mixteca · 2026*

</div>

---

## ✨ ¿Qué es?

Pythonizer recibe código **Java** y lo traduce a **Python**, recorriendo las fases clásicas de un compilador. Cada fase tiene su propia ventana en la aplicación, así que se puede ver qué hace el compilador paso a paso: tokens, autómatas, conjuntos, tablas LR, árboles y el código generado.

## 🧩 Fases del compilador

| Fase | Qué hace | Implementaciones |
|:---:|---|---|
| **1 · Léxico** | Divide el código fuente en tokens | AFD propio · Flex |
| **2 · Sintáctico** | Valida la estructura con la gramática de Java | Primeros/Siguientes · Colección canónica · Tabla de análisis · Analizador LR · Bison |
| **3 · Semántico** | Revisa tipos y significado con acciones semánticas | Esquema de traducción · Analizador LR semántico · Bison |
| **4 · Traducción** | Genera el código Python equivalente | Transpilador de proyectos completos (paquetes y clases entre archivos) |

## 🖥️ Características de la interfaz

- Editor de código con explorador de archivos
- Ventanas agrupadas por fase del compilador
- Zoom y sesión persistente
- Paleta de colores configurable
- Resultados guardados en `Resultados/`

## 🚀 Instalación y uso

**Requisitos:** Python 3, y `flex`, `bison` y `gcc` en el `PATH` para las fases que usan Flex/Bison.

```bash
git clone https://github.com/Utemitas/Pythonizer.git
cd Pythonizer

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/main.py
```

> 💡 **Windows:** si Bison está instalado en una ruta con espacios (por ejemplo, GnuWin32 en `Program Files`), Pythonizer intenta usar la ruta corta; si no puede, instálalo en una ruta sin espacios.

## 📁 Estructura

```
Pythonizer/
├── src/
│   ├── main.py              # Punto de entrada
│   ├── rutas.py             # Rutas centralizadas del proyecto
│   ├── dominio/             # Lógica de cada fase (AFD, gramáticas, LR, .l/.y, generación)
│   ├── aplicacion/          # Casos de uso que conectan dominio e interfaz
│   ├── infraestructura/     # Compilación y ejecución de Flex/Bison
│   └── presentacion/        # Ventanas PyQt6 por fase
├── tests/                   # Programas Java y gramáticas de prueba por fase
├── Resultados/              # Salidas generadas
├── AFD/  regExp/  uml/      # Autómatas, expresiones regulares y diagramas
└── assets/                  # Bocetos de diseño
```

## 🧪 Pruebas

En `tests/` hay programas Java de ejemplo (`tests/Java/test*.java`) y proyectos con paquetes (`tests/transpilador/Tienda`, `tests/transpilador/Biblioteca`) para probar cada fase desde la interfaz.

## 👥 Autoría

El diseño, la gramática y el código de Pythonizer son trabajo del equipo:

- **Esteban de Jesús Santiago Torres**
- **Isaac Herrera Hernández**
- **Kiran Isaac Hernández Flores**

Claude (Anthropic) solo ayudó con la documentación y este README.
