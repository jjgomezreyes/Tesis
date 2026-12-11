"""
Carga y limpieza de las dos bases del proyecto.

- Base unificada (SECOP I + SECOP II, 2012–2025): base principal.
- Base de ejecución (hoja "Hoja1", 2016–2026): base complementaria con
  adiciones, rubro, origen de los recursos y causal.

Regla general (observación 1.2 del director): un dato que no se puede leer es
un faltante (NaN), nunca un cero, y cuántos hay se reporta.

Ninguna función exporta nombres ni documentos de personas: el proveedor se
conserva solo como un identificador anonimizado (hash) para poder medir
concentración y cruzar bases.
"""
import hashlib
import re
import unicodedata

import numpy as np
import pandas as pd

from . import config as cfg
from .sectores import clasificar_sector


# ==============================================================================
# Utilidades
# ==============================================================================
def normalizar_texto(s):
    """Minúsculas, sin tildes ni signos, espacios simples."""
    if pd.isna(s):
        return ""
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9ñ ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def anonimizar(valor):
    """Identificador estable y no reversible a simple vista para un documento."""
    if pd.isna(valor):
        return np.nan
    doc = re.sub(r"\D", "", str(valor).split(".")[0])
    if not doc:
        return np.nan
    return hashlib.sha256(("secop-monteria-" + doc).encode()).hexdigest()[:12]


def leer_monto(serie):
    """Convierte montos guardados como número o como texto ('$4,206,254,676.00').

    Devuelve (serie numérica, número de valores no legibles).
    """
    def _uno(x):
        if pd.isna(x):
            return np.nan
        if isinstance(x, (int, float, np.integer, np.floating)):
            return float(x)
        txt = re.sub(r"[$\s]", "", str(x)).replace(",", "")
        try:
            return float(txt)
        except ValueError:
            return np.nan

    num = serie.map(_uno)
    no_legibles = int((serie.notna() & num.isna()).sum())
    return num.astype(float), no_legibles


def a_pesos_constantes(valor, anio):
    """Pesos del año de firma -> pesos constantes de diciembre de 2025."""
    ipc = anio.map(cfg.IPC_DIC)
    return valor * cfg.IPC_DIC[cfg.ANIO_BASE_PRECIOS] / ipc


def a_smmlv(valor, anio):
    """Pesos del año de firma -> número de salarios mínimos de ese año."""
    return valor / anio.map(cfg.SMMLV)


def estandarizar_modalidad(txt):
    t = normalizar_texto(txt)
    if "directa" in t:
        return "Contratación directa"
    if "minima" in t:
        return "Mínima cuantía"
    if "subasta" in t:
        return "Selección abreviada (subasta inversa)"
    if "abreviada" in t or "menor cuantia" in t:
        return "Selección abreviada (menor cuantía)"
    if "licitacion" in t:
        return "Licitación pública"
    if "merito" in t:
        return "Concurso de méritos"
    if "acuerdo" in t and "marco" in t:
        return "Acuerdo marco de precios"
    if "especial" in t or "sin animo de lucro" in t or "355" in t:
        return "Régimen especial"
    return "Sin información"


def agrupar_modalidad(mod):
    """Siete modalidades -> cinco grupos comparables entre las dos bases."""
    if mod.startswith("Selección abreviada"):
        return "Selección abreviada"
    if mod in ("Contratación directa", "Mínima cuantía", "Licitación pública",
               "Concurso de méritos"):
        return mod
    return "Otras"


def estandarizar_tipo(txt):
    t = normalizar_texto(txt)
    reglas = [
        ("prestacion de servicios", "Prestación de servicios"),
        ("apoyo a la gestion", "Prestación de servicios"),
        ("interventoria", "Interventoría"),
        ("obra", "Obra"),
        ("suministro", "Suministro"),
        ("compraventa", "Compraventa"),
        ("consultoria", "Consultoría"),
        ("arrendamiento", "Arrendamiento"),
        ("credito publico", "Operaciones de crédito público"),
        ("seguro", "Seguros"),
        ("convenio", "Convenio"),
    ]
    for clave, etiqueta in reglas:
        if clave in t:
            return etiqueta
    return "Otro"


def _marcar_intervalos(fechas, intervalos):
    marca = pd.Series(False, index=fechas.index)
    for ini, fin in intervalos:
        marca |= fechas.between(ini, fin)
    return marca.where(fechas.notna())


# ==============================================================================
# Base unificada (SECOP I + SECOP II)
# ==============================================================================
def corregir_fecha_firma_original(df, reporte):
    """Corrección de fechas aplicada a la base ORIGINAL al armar la base consolidada (obs. 1.3).

    SECOP I: viene como fecha y está bien.
    SECOP II: viene mezclada. Las guardadas como texto están en formato
    mes/día/año. Las que Excel convirtió a fecha tienen el día y el mes
    invertidos (todas tienen día <= 12, que es justo el caso en que la
    conversión ambigua es posible), así que se intercambian.
    En la base consolidada estas fechas ya vienen corregidas; la función se
    conserva para documentar la corrección en el cuaderno 01.
    """
    fecha = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    es_s1 = df["Origen Datos"].eq("SECOP I")
    es_txt = df["Fecha Firma"].map(lambda x: isinstance(x, str))

    fecha[es_s1] = pd.to_datetime(df.loc[es_s1, "Fecha Firma"], errors="coerce")

    m_txt = ~es_s1 & es_txt
    fecha[m_txt] = pd.to_datetime(df.loc[m_txt, "Fecha Firma"], format="%m/%d/%Y", errors="coerce")

    m_inv = ~es_s1 & ~es_txt & df["Fecha Firma"].notna()
    leida = pd.to_datetime(df.loc[m_inv, "Fecha Firma"], errors="coerce")
    corregida = pd.to_datetime(
        dict(year=leida.dt.year, month=leida.dt.day, day=leida.dt.month), errors="coerce"
    )
    fecha[m_inv] = corregida

    reporte["fechas_secop2_texto_mdy"] = int(m_txt.sum())
    reporte["fechas_secop2_invertidas_corregidas"] = int(m_inv.sum())
    reporte["fechas_secop2_que_cambian_de_mes"] = int((corregida.dt.month != leida.dt.month).sum())
    reporte["fecha_firma_no_legible"] = int(fecha.isna().sum())
    return fecha


def _leer_fecha_firma(df, reporte):
    """En la base consolidada todas las fechas de firma son fechas reales: se leen tal cual."""
    fecha = pd.to_datetime(df["Fecha Firma"], errors="coerce")
    reporte["fecha_firma_no_legible"] = int(fecha.isna().sum())
    return fecha


def _leer_fecha_iso(serie):
    """Fechas de inicio y fin: SECOP I como fecha; SECOP II como 'aaaa/mm/dd'."""
    def _uno(x):
        if pd.isna(x):
            return pd.NaT
        if hasattr(x, "year"):
            return pd.Timestamp(x)
        txt = str(x).strip()
        for fmt in ("%Y/%m/%d", "%m/%d/%Y"):
            try:
                return pd.to_datetime(txt, format=fmt)
            except ValueError:
                continue
        return pd.NaT          # p. ej. "no encontrado"
    return serie.map(_uno).astype("datetime64[ns]")


def cargar_unificada():
    """Carga, limpia y documenta la base unificada.

    Devuelve (df_limpio, reporte, df_duplicados_eliminados).
    """
    reporte = {}
    crudo = pd.read_excel(cfg.RUTA_BASE, sheet_name=cfg.HOJA_UNIFICADA)
    crudo.columns = crudo.columns.str.strip()
    reporte["registros_crudos"] = len(crudo)
    df = crudo.copy()

    # --- Fechas --------------------------------------------------------------
    df["fecha_firma"] = _leer_fecha_firma(df, reporte)
    df["fecha_inicio"] = _leer_fecha_iso(df["Fecha Inicio Ejecución"])
    df["fecha_fin"] = _leer_fecha_iso(df["Fecha Fin Ejecución"])
    df["anio"] = df["Año Firma"].astype(int)
    reporte["anio_firma_distinto_de_fecha"] = int((df["fecha_firma"].dt.year != df["anio"]).sum())
    df["mes"] = df["fecha_firma"].dt.to_period("M")
    df["firma_posterior_inicio"] = (df["fecha_inicio"] < df["fecha_firma"]).where(
        df["fecha_inicio"].notna() & df["fecha_firma"].notna()
    )
    df["fin_anterior_inicio"] = (df["fecha_fin"] < df["fecha_inicio"]).where(
        df["fecha_inicio"].notna() & df["fecha_fin"].notna()
    )
    reporte["firma_posterior_inicio"] = int(df["firma_posterior_inicio"].eq(True).sum())

    # --- Valores --------------------------------------------------------------
    df["valor_corriente"], reporte["valor_no_legible"] = leer_monto(df["Valor Contrato (COP)"])
    reporte["valor_menor_o_igual_cero"] = int((df["valor_corriente"] <= 0).sum())
    # Un valor <= 0 no es un contrato con valor: se trata como faltante en los cálculos
    df["valor_valido"] = df["valor_corriente"].where(df["valor_corriente"] > 0)
    df["valor_constante"] = a_pesos_constantes(df["valor_valido"], df["anio"])
    df["valor_smmlv"] = a_smmlv(df["valor_valido"], df["anio"])
    df["log_valor_constante"] = np.log10(df["valor_constante"])

    # --- Categorías -----------------------------------------------------------
    df["modalidad"] = df["Modalidad Contratación"].map(estandarizar_modalidad)
    df["modalidad_grupo"] = df["modalidad"].map(agrupar_modalidad)
    df["tipo"] = df["Tipo Contrato"].map(estandarizar_tipo)
    df["objeto_norm"] = df["Objeto del Contrato"].map(normalizar_texto)
    df["sector"] = [clasificar_sector(o, t) for o, t in zip(df["objeto_norm"], df["tipo"])]
    df["periodo"] = df["anio"].map(cfg.periodo_de)
    df["fuente"] = df["Origen Datos"]

    # --- Calendario político ---------------------------------------------------
    f = df["fecha_firma"]
    df["ventana_garantias"] = _marcar_intervalos(f, cfg.VENTANAS_PRESIDENCIALES)
    previas = [(i - pd.Timedelta(days=cfg.DIAS_ANTICIPACION), i - pd.Timedelta(days=1))
               for i, _ in cfg.VENTANAS_PRESIDENCIALES]
    df["previo_garantias"] = _marcar_intervalos(f, previas)
    df["ventana_local"] = _marcar_intervalos(f, cfg.VENTANAS_LOCALES)
    df["ultimo_semestre"] = _marcar_intervalos(f, cfg.ULTIMOS_SEMESTRES)

    # --- Identificadores -------------------------------------------------------
    df["proveedor_id"] = df["Doc. Proveedor"].map(anonimizar)
    df["sin_bpin"] = ~df["Código BPIN"].astype(str).str.fullmatch(r"\s*\d{6,}\s*")
    df["sin_documento_proveedor"] = df["proveedor_id"].isna()
    df["id_contrato"] = df["ID Contrato / Num. Contrato"].astype(str).str.strip()
    df["num_proceso"] = df["Número de Proceso"].astype(str).str.strip()
    df["llave_cruce"] = [
        _llave_unificada(fuente, idc, proc)
        for fuente, idc, proc in zip(df["fuente"], df["id_contrato"], df["num_proceso"])
    ]

    # Indicador de identificador repetido (solo descriptivo, NO criterio de borrado)
    df["id_repetido"] = df.duplicated(["fuente", "anio", "id_contrato"], keep=False)

    # --- Deduplicación (obs. 1.1) ---------------------------------------------
    # Duplicado = mismo contrato: fuente, identificador, número de proceso,
    # proveedor y valor. El identificador solo no basta: en SECOP I se repite
    # entre procesos distintos.
    llave = ["fuente", "id_contrato", "num_proceso", "proveedor_id", "valor_corriente"]
    dup = df.duplicated(llave, keep="first")
    reporte["duplicados_exactos_todas_columnas"] = int(crudo.duplicated(keep="first").sum())
    reporte["duplicados_llave_contrato"] = int(dup.sum())
    reporte["registros_identificador_repetido"] = int(df["id_repetido"].sum())
    eliminados = df.loc[dup, ["fuente", "anio", "id_contrato", "num_proceso", "valor_corriente"]]
    df = df.loc[~dup].copy()
    reporte["registros_limpios"] = len(df)

    # --- Columnas de salida (sin nombres ni documentos de personas) -----------
    columnas = [
        "fuente", "anio", "mes", "periodo", "fecha_firma", "fecha_inicio", "fecha_fin",
        "id_contrato", "num_proceso", "llave_cruce", "Estado Contrato",
        "modalidad", "modalidad_grupo", "tipo", "sector", "objeto_norm",
        "valor_corriente", "valor_valido", "valor_constante", "valor_smmlv",
        "log_valor_constante", "proveedor_id",
        "sin_bpin", "sin_documento_proveedor", "id_repetido",
        "firma_posterior_inicio", "fin_anterior_inicio",
        "ventana_garantias", "previo_garantias", "ventana_local", "ultimo_semestre",
    ]
    df = df[columnas].rename(columns={"Estado Contrato": "estado"}).reset_index(drop=True)
    return df, reporte, eliminados


def _llave_unificada(fuente, id_contrato, num_proceso):
    """Llave para cruzar con la base de ejecución.

    SECOP I: el identificador es número + año (p. ej. '2352019' = 235 de 2019).
    SECOP II: el número de proceso tiene la forma 'CD-SEM-587-2025' o '511-2020'.
    """
    if fuente == "SECOP I":
        m = re.fullmatch(r"\D*0*(\d+?)(20\d\d)", id_contrato.replace(" ", ""))
        return f"{int(m.group(1))}-{m.group(2)}" if m else np.nan
    m = re.search(r"(\d+)-(20\d\d)\s*$", num_proceso)
    return f"{int(m.group(1))}-{m.group(2)}" if m else np.nan


# ==============================================================================
# Base de ejecución (Hoja1)
# ==============================================================================
ORIGENES = ["Recursos Propios", "Nación SGP", "Nación SGR", "Mixtos", "Otros",
            "Municipales", "Departamentales", "Crédito", "Cofinanciación"]


def primer_origen(txt):
    """El origen se concatena por cada registro presupuestal: tomamos el primero."""
    if pd.isna(txt):
        return np.nan
    t = str(txt).strip()
    for o in ORIGENES:
        if t.lower().startswith(o.lower()):
            return o
    return t.split()[0]


def contar_registros(txt):
    """Número de registros presupuestales (RP) o certificados (CDP) en la celda."""
    if pd.isna(txt):
        return 0
    return len(re.findall(r"\d+", str(txt)))


def cargar_ejecucion():
    """Carga y limpia la base de ejecución. Devuelve (df_limpio, reporte)."""
    reporte = {}
    crudo = pd.read_excel(cfg.RUTA_BASE, sheet_name=cfg.HOJA_EJECUCION)
    reporte["registros_crudos"] = len(crudo)

    # Filas sin entidad, código, objeto ni fechas: son renglones presupuestales
    # (rubro, apropiación, CDP, RP) y no contratos (obs. 1.2).
    no_contrato = crudo["ENTIDAD"].isna() & crudo["CÓDIGOCONTRATO"].isna()
    reporte["filas_sin_contrato_excluidas"] = int(no_contrato.sum())
    df = crudo.loc[~no_contrato].copy()

    # Montos: 970 vienen como texto con signo de pesos (vigencias 2016–2017)
    es_texto = df["VALOR INICIALCONTRATO"].map(lambda x: isinstance(x, str))
    reporte["valores_texto_convertidos"] = int(es_texto.sum())
    df["valor_inicial"], reporte["valor_inicial_no_legible"] = leer_monto(df["VALOR INICIALCONTRATO"])
    df["adiciones"], reporte["adiciones_no_legibles"] = leer_monto(df["ADICIONES"])
    reporte["valor_inicial_cero"] = int((df["valor_inicial"] == 0).sum())

    # Fechas: texto 'aaaa/mm/dd' o fecha de Excel (verificado: coherentes)
    df["fecha_firma"] = _leer_fecha_iso(df["FECHASUSCRIPCION"])
    df["fecha_inicio"] = _leer_fecha_iso(df["FECHAACTA DE INICIO"])
    df["fecha_creacion"] = pd.to_datetime(df["FECHACREACIÓN"], format="%Y/%m/%d %I:%M:%S %p", errors="coerce")
    df.loc[df["fecha_creacion"].isna(), "fecha_creacion"] = pd.to_datetime(
        df.loc[df["fecha_creacion"].isna(), "FECHACREACIÓN"], errors="coerce")
    df["anio"] = df["fecha_firma"].dt.year
    df["vigencia"] = pd.to_numeric(df["VIGENCIA"].astype(str).str[:4], errors="coerce")
    df["mes"] = df["fecha_firma"].dt.to_period("M")
    df["plazo_pactado_dias"] = df["TIEMPO EJECUCIÓN"]

    df["valor_valido"] = df["valor_inicial"].where(df["valor_inicial"] > 0)
    anio_precios = df["anio"].clip(upper=cfg.ANIO_BASE_PRECIOS)
    df["valor_constante"] = a_pesos_constantes(df["valor_valido"], anio_precios)
    df["valor_smmlv"] = a_smmlv(df["valor_valido"], anio_precios)
    df["log_valor_constante"] = np.log10(df["valor_constante"])

    df["tiene_adicion"] = (df["adiciones"] > 0).astype(int)
    df["modalidad"] = df["MODALIDADCONTRATACIÓN"].map(estandarizar_modalidad)
    df["modalidad_grupo"] = df["modalidad"].map(agrupar_modalidad)
    df["tipo"] = df["TIPOCONTRATO"].map(estandarizar_tipo)
    df["causal"] = df["CAUSAL CONTRATO"].map(normalizar_texto)
    df["objeto_norm"] = df["OBJETOCONTRATO"].map(normalizar_texto)
    df["sector"] = [clasificar_sector(o, t) for o, t in zip(df["objeto_norm"], df["tipo"])]
    df["tipo_contratista"] = df["TIPO"].fillna("Sin información")

    # Variables que se acumulan después de la firma (no usar como predictoras)
    df["n_rp"] = df["RPS"].map(contar_registros)
    df["n_cdp"] = df["CDPS"].map(contar_registros)
    df["origen_concatenado"] = df["Origen Recursos"].astype(str).str.split().str.len() > 2
    df["origen_primero"] = df["Origen Recursos"].map(primer_origen)
    df["dias_firma_a_creacion"] = (df["fecha_creacion"] - df["fecha_firma"]).dt.days

    df["proveedor_id"] = df["NIT.1"].map(anonimizar)
    df["codigo"] = df["CÓDIGOCONTRATO"].astype(str).str.strip()
    m = df["codigo"].str.extract(r"(\d+)-(20\d\d)\s*$")
    df["llave_cruce"] = np.where(m[0].notna(), m[0].astype(float).astype("Int64").astype(str) + "-" + m[1], np.nan)

    reporte["registros_limpios"] = len(df)
    reporte["contratos_con_adicion"] = int(df["tiene_adicion"].sum())

    columnas = [
        "anio", "vigencia", "mes", "fecha_firma", "fecha_inicio", "fecha_creacion",
        "codigo", "llave_cruce", "modalidad", "modalidad_grupo", "tipo", "causal",
        "sector", "objeto_norm", "tipo_contratista", "valor_inicial", "valor_valido",
        "valor_constante", "valor_smmlv", "log_valor_constante", "adiciones",
        "tiene_adicion", "plazo_pactado_dias", "n_rp", "n_cdp", "origen_primero",
        "origen_concatenado", "dias_firma_a_creacion", "proveedor_id",
    ]
    return df[columnas].reset_index(drop=True), reporte
