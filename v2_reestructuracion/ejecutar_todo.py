"""
Ejecuta los nueve cuadernos en orden y compila el documento.

Uso (desde la carpeta v2_reestructuracion):
    python ejecutar_todo.py            # cuadernos + PDF
    python ejecutar_todo.py --sin-pdf  # solo cuadernos

Cada cuaderno se ejecuta de principio a fin y se guarda con sus salidas, así
que el repositorio siempre muestra el resultado de la última ejecución.
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

import nbformat
from nbclient import NotebookClient

RAIZ = Path(__file__).resolve().parent
CUADERNOS = sorted((RAIZ / "notebooks").glob("0*.ipynb"))


def ejecutar(ruta):
    nb = nbformat.read(ruta, as_version=4)
    NotebookClient(nb, timeout=1800, kernel_name="python3",
                   resources={"metadata": {"path": str(ruta.parent)}}).execute()
    nbformat.write(nb, ruta)


def compilar_pdf():
    latex = RAIZ / "latex"
    if not shutil.which("latexmk"):
        print("No se encontró latexmk: compile latex/main.tex en Overleaf o con su instalación de LaTeX.")
        return
    subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
                   cwd=latex, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["latexmk", "-c"], cwd=latex, check=True, stdout=subprocess.DEVNULL)
    print("PDF:", latex / "main.pdf")


if __name__ == "__main__":
    for ruta in CUADERNOS:
        t = time.time()
        print(f"→ {ruta.name} ...", end=" ", flush=True)
        ejecutar(ruta)
        print(f"listo ({time.time() - t:.0f} s)")
    if "--sin-pdf" not in sys.argv:
        compilar_pdf()
