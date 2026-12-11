"""
Parámetros del proyecto: rutas, series macroeconómicas y calendario político.

Todo valor que no sale de los datos de contratación está aquí, con su fuente,
para que se pueda revisar y citar en el documento.
"""
from pathlib import Path

import pandas as pd

# ------------------------------------------------------------------------------
# Rutas
# ------------------------------------------------------------------------------
RAIZ_V2 = Path(__file__).resolve().parents[1]          # v2_reestructuracion/
RAIZ_REPO = RAIZ_V2.parent                              # Tesis/
# Base de trabajo: la original (descarga de julio de 2026) con las fechas de firma de SECOP II
# corregidas, más los contratos de SECOP I de 2020 y de SECOP II de agosto a diciembre de 2025
# (descargas de diciembre de 2026 en datos.gov.co, conjuntos f789-7hwg y jbjy-vk9h).
RUTA_BASE = RAIZ_V2 / "data" / "raw" / "BASE DE DATOS consolidada.xlsx"
# Base original, sin tocar: solo se usa en el cuaderno 01 para documentar la corrección de fechas.
RUTA_BASE_ORIGINAL = RAIZ_REPO / "data" / "raw" / "BASE DE DATOS.xlsx"
HOJA_UNIFICADA = "Base_Unificada_2012_2025"
HOJA_EJECUCION = "Hoja1"

DIR_PROCESADOS = RAIZ_V2 / "data" / "processed"
DIR_TABLAS = RAIZ_V2 / "outputs" / "tablas"
DIR_FIGURAS = RAIZ_V2 / "outputs" / "figuras"
DIR_TABLERO = RAIZ_V2 / "tablero"

for _d in (DIR_PROCESADOS, DIR_TABLAS, DIR_FIGURAS, DIR_TABLERO):
    _d.mkdir(parents=True, exist_ok=True)

SEMILLA = 42
ANIO_MIN, ANIO_MAX = 2012, 2025          # periodo de estudio
ANIO_BASE_PRECIOS = 2025                 # pesos constantes de 2025

# ------------------------------------------------------------------------------
# IPC total nacional, índice de diciembre (base diciembre de 2018 = 100).
# Construido encadenando las variaciones anuales de diciembre publicadas por el
# DANE (boletines técnicos del IPC de diciembre de cada año):
# 2012: 2.44 %, 2013: 1.94 %, 2014: 3.66 %, 2015: 6.77 %, 2016: 5.75 %,
# 2017: 4.09 %, 2018: 3.18 %, 2019: 3.80 %, 2020: 1.61 %, 2021: 5.62 %,
# 2022: 13.12 %, 2023: 9.28 %, 2024: 5.20 %, 2025: 5.10 %.
# PENDIENTE: contrastar con el anexo "Índices - series de empalme" del DANE
# antes de la versión final (las diferencias esperadas son de redondeo).
# ------------------------------------------------------------------------------
VARIACION_DIC = {
    2013: 1.94, 2014: 3.66, 2015: 6.77, 2016: 5.75, 2017: 4.09, 2018: 3.18,
    2019: 3.80, 2020: 1.61, 2021: 5.62, 2022: 13.12, 2023: 9.28, 2024: 5.20,
    2025: 5.10,
}


def _construir_ipc():
    ipc = {2018: 100.0}
    for anio in range(2019, 2026):
        ipc[anio] = ipc[anio - 1] * (1 + VARIACION_DIC[anio] / 100)
    for anio in range(2017, 2011, -1):
        ipc[anio] = ipc[anio + 1] / (1 + VARIACION_DIC[anio + 1] / 100)
    return {k: round(v, 2) for k, v in sorted(ipc.items())}


IPC_DIC = _construir_ipc()

# ------------------------------------------------------------------------------
# Salario mínimo mensual legal vigente (pesos), decretos anuales del Gobierno
# nacional. Se usa para expresar cuantías en la unidad de los umbrales legales.
# ------------------------------------------------------------------------------
SMMLV = {
    2012: 566_700, 2013: 589_500, 2014: 616_000, 2015: 644_350,
    2016: 689_455, 2017: 737_717, 2018: 781_242, 2019: 828_116,
    2020: 877_803, 2021: 908_526, 2022: 1_000_000, 2023: 1_160_000,
    2024: 1_300_000, 2025: 1_423_500,
}

# ------------------------------------------------------------------------------
# Periodos de gobierno municipal (año de firma)
# ------------------------------------------------------------------------------
PERIODOS = [
    (2012, 2015, "2012–2015"),
    (2016, 2019, "2016–2019"),
    (2020, 2023, "2020–2023"),
    (2024, 2025, "2024–2025 (parcial)"),
]
ORDEN_PERIODOS = [p[2] for p in PERIODOS]


def periodo_de(anio):
    for ini, fin, etiqueta in PERIODOS:
        if ini <= anio <= fin:
            return etiqueta
    return None


# ------------------------------------------------------------------------------
# Calendario político (Ley 996 de 2005)
# Ventana presidencial (art. 33): restricción a la contratación directa desde
# cuatro meses antes de la primera vuelta hasta la segunda vuelta.
# Ventana local (parágrafo art. 38): prohibición de convenios
# interadministrativos en los cuatro meses previos a las elecciones locales.
# ------------------------------------------------------------------------------
VENTANAS_PRESIDENCIALES = [
    (pd.Timestamp("2014-01-25"), pd.Timestamp("2014-06-15")),
    (pd.Timestamp("2018-01-27"), pd.Timestamp("2018-06-17")),
    (pd.Timestamp("2022-01-29"), pd.Timestamp("2022-06-19")),
]
VENTANAS_LOCALES = [
    (pd.Timestamp("2015-06-25"), pd.Timestamp("2015-10-25")),
    (pd.Timestamp("2019-06-27"), pd.Timestamp("2019-10-27")),
    (pd.Timestamp("2023-06-29"), pd.Timestamp("2023-10-29")),
]
# Último semestre de cada gobierno municipal
ULTIMOS_SEMESTRES = [
    (pd.Timestamp("2015-07-01"), pd.Timestamp("2015-12-31")),
    (pd.Timestamp("2019-07-01"), pd.Timestamp("2019-12-31")),
    (pd.Timestamp("2023-07-01"), pd.Timestamp("2023-12-31")),
]
DIAS_ANTICIPACION = 14   # días previos al inicio de la ventana presidencial

# ------------------------------------------------------------------------------
# Estilo de figuras (Okabe-Ito: distinguible con daltonismo y en grises)
# ------------------------------------------------------------------------------
PALETA = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7",
          "#56B4E9", "#F0E442", "#000000", "#999999"]
COLOR_MODALIDAD = {
    "Contratación directa": "#0072B2",
    "Mínima cuantía": "#E69F00",
    "Selección abreviada": "#009E73",
    "Licitación pública": "#D55E00",
    "Concurso de méritos": "#CC79A7",
    "Otras": "#999999",
}
COLOR_PERIODO = dict(zip(ORDEN_PERIODOS, ["#56B4E9", "#0072B2", "#E69F00", "#D55E00"]))
