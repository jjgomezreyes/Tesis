"""
Guardado de tablas, figuras y cifras clave.

Para que el documento y el código nunca se contradigan (observación 8 del
director, "coherencia de cifras"):

- Cada tabla se guarda en CSV (para revisar) y en un fragmento LaTeX
  (outputs/tablas/*.tex) que el documento incluye con \\input.
- Cada figura se guarda en PDF (para LaTeX) y PNG (para el README y el tablero).
- Cada cifra que se cita en el texto se registra en outputs/cifras.json y se
  convierte en un comando LaTeX (\\cifra{nombre}) en latex/cifras.tex.
"""
import json
import math

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config as cfg

RUTA_CIFRAS = cfg.RAIZ_V2 / "outputs" / "cifras.json"
ANCHO_TEXTO = 6.3   # pulgadas: ancho de la caja de texto del documento


# ------------------------------------------------------------------------------
# Formato numérico: punto decimal y espacio fino para los miles
# ------------------------------------------------------------------------------
def fmt(x, dec=0, latex=True, pct=False):
    if x is None or (isinstance(x, float) and math.isnan(x)) or x is pd.NA:
        return "--" if latex else ""
    if isinstance(x, (str,)):
        return x
    s = f"{x:,.{dec}f}"
    s = s.replace(",", "\\," if latex else " ")
    if pct:
        s += "\\,\\%" if latex else " %"
    return s


# ------------------------------------------------------------------------------
# Cifras citadas en el texto
# ------------------------------------------------------------------------------
def _cargar():
    if RUTA_CIFRAS.exists():
        return json.loads(RUTA_CIFRAS.read_text(encoding="utf-8"))
    return {}


def registrar(nombre, valor, dec=0, pct=False):
    """Registra una cifra para el texto. `nombre` solo letras (macro LaTeX)."""
    assert nombre.isalpha(), "El nombre de la cifra solo puede tener letras"
    cifras = _cargar()
    if isinstance(valor, (np.integer,)):
        valor = int(valor)
    if isinstance(valor, (np.floating,)):
        valor = float(valor)
    cifras[nombre] = {"valor": valor, "texto": fmt(valor, dec, True, pct)}
    RUTA_CIFRAS.write_text(json.dumps(cifras, ensure_ascii=False, indent=1, sort_keys=True),
                           encoding="utf-8")
    return None


def registrar_texto(nombre, texto):
    assert nombre.isalpha()
    cifras = _cargar()
    cifras[nombre] = {"valor": texto, "texto": texto}
    RUTA_CIFRAS.write_text(json.dumps(cifras, ensure_ascii=False, indent=1, sort_keys=True),
                           encoding="utf-8")


def escribir_cifras_latex(ruta):
    cifras = _cargar()
    lineas = ["% Archivo generado por los cuadernos. No editar a mano.",
              "\\makeatletter"]
    for k, v in sorted(cifras.items()):
        lineas.append(f"\\@namedef{{cifra@{k}}}{{{v['texto']}}}")
        # Versión para el abstract en inglés: sin espacio antes del signo de porcentaje
        lineas.append(f"\\@namedef{{cifraen@{k}}}{{{v['texto'].replace(chr(92) + ',' + chr(92) + '%', chr(92) + '%')}}}")
    lineas += ["\\makeatother",
               "\\newcommand{\\cifra}[1]{\\ifcsname cifra@#1\\endcsname\\csname cifra@#1\\endcsname"
               "\\else\\textbf{??#1??}\\fi}",
               "\\newcommand{\\cifraen}[1]{\\ifcsname cifraen@#1\\endcsname\\csname cifraen@#1\\endcsname"
               "\\else\\textbf{??#1??}\\fi}"]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return len(cifras)


# ------------------------------------------------------------------------------
# Tablas
# ------------------------------------------------------------------------------
def guardar_tabla(df, nombre, formatos=None, alineacion=None, indice=False, encabezado=None):
    """Guarda CSV y un tabular booktabs listo para \\input en LaTeX.

    formatos: dict columna -> número de decimales (o función).
    """
    df.to_csv(cfg.DIR_TABLAS / f"{nombre}.csv", index=indice, encoding="utf-8-sig")
    d = df.reset_index() if indice else df.copy()
    formatos = formatos or {}
    if alineacion is None:
        alineacion = "".join("l" if d[c].dtype == object else "r" for c in d.columns)

    def celda(col, v):
        f = formatos.get(col)
        if callable(f):
            return f(v)
        if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
            return fmt(v, f if f is not None else (0 if float(v).is_integer() else 2))
        return _escapar(str(v))

    filas = [encabezado] if encabezado else [" & ".join(_escapar(str(c)) for c in d.columns) + r" \\"]
    cuerpo = []
    for _, fila in d.iterrows():
        cuerpo.append(" & ".join(celda(c, fila[c]) for c in d.columns) + r" \\")
    tex = "\n".join([
        f"\\begin{{tabular}}{{{alineacion}}}", r"\toprule", *filas, r"\midrule",
        *cuerpo, r"\bottomrule", r"\end{tabular}",
    ])
    (cfg.DIR_TABLAS / f"{nombre}.tex").write_text(tex + "\n", encoding="utf-8")
    return d


def _escapar(s):
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"),
                 ("#", r"\#"), ("_", r"\_"), ("–", "--")]:
        s = s.replace(a, b)
    return s


# ------------------------------------------------------------------------------
# Figuras
# ------------------------------------------------------------------------------
def estilo():
    mpl.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 8.5,
        "axes.titlesize": 9,
        "axes.labelsize": 8.5,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "figure.dpi": 110,
        "savefig.bbox": "tight",
        "axes.prop_cycle": mpl.cycler(color=cfg.PALETA),
        "axes.formatter.use_locale": False,
    })


def figura(alto=3.0, ancho=ANCHO_TEXTO, **kw):
    return plt.subplots(figsize=(ancho, alto), **kw)


def guardar_figura(fig, nombre):
    fig.savefig(cfg.DIR_FIGURAS / f"{nombre}.pdf")
    fig.savefig(cfg.DIR_FIGURAS / f"{nombre}.png", dpi=200)


def miles(x, _pos=None):
    return f"{x:,.0f}".replace(",", " ")
