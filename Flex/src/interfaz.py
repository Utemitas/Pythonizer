import subprocess
import os

def analizar(nombre_archivo):
    if not os.path.isfile(nombre_archivo):
        print(f"El archivo '{nombre_archivo}' no existe.")
        return

    if not nombre_archivo.endswith(".java"):
        print("Advertencia: el archivo no tiene extension .java")

    resultado = subprocess.run(
        ["./analizador", nombre_archivo],
        capture_output=True,
        text=True
    )


if __name__ == "__main__":
    nombre_archivo = input("Ingrese el nombre del archivo .java a analizar: ")
    analizar(nombre_archivo)
