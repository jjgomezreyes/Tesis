"""Utilidades comunes de evaluación y preparación de variables para los modelos."""
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

# Palabras vacías en español (sin tildes, porque el texto ya está normalizado)
PALABRAS_VACIAS = sorted(set("""
a al algo algunas algunos ante antes como con contra cual cuando de del desde donde durante e el ella
ellas ellos en entre era es esa esas ese eso esos esta estas este esto estos fue fueron ha han hasta la las
le les lo los mas me mi mientras muy no nos o otra otras otro otros para pero por porque que quien se ser si
sin sobre su sus tambien tanto te todo todos tu un una unas uno unos y ya
municipio monteria cordoba alcaldia contrato objeto
""".split()))


def bootstrap_metricas(y, p, n=2000, semilla=42):
    """Intervalos de confianza al 95 % por bootstrap para ROC-AUC y PR-AUC."""
    rng = np.random.default_rng(semilla)
    y, p = np.asarray(y), np.asarray(p)
    aucs, aps = [], []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() == y[i].max():
            continue
        aucs.append(roc_auc_score(y[i], p[i]))
        aps.append(average_precision_score(y[i], p[i]))
    return np.percentile(aucs, [2.5, 97.5]), np.percentile(aps, [2.5, 97.5])


def precision_en_k(y, p, k):
    orden = np.argsort(-np.asarray(p))[:k]
    return float(np.asarray(y)[orden].mean())


def recall_en_k(y, p, k):
    y = np.asarray(y)
    orden = np.argsort(-np.asarray(p))[:k]
    return float(y[orden].sum() / max(y.sum(), 1))


def evaluar(nombre, y, p, ks=(25, 50, 100)):
    (auc_li, auc_ls), (ap_li, ap_ls) = bootstrap_metricas(y, p)
    fila = {"Modelo": nombre,
            "ROC-AUC": roc_auc_score(y, p), "IC ROC-AUC": f"[{auc_li:.2f}, {auc_ls:.2f}]",
            "PR-AUC": average_precision_score(y, p), "IC PR-AUC": f"[{ap_li:.2f}, {ap_ls:.2f}]"}
    for k in ks:
        fila[f"Precisión@{k}"] = precision_en_k(y, p, k)
    return fila


def nombre_original(col):
    """Agrupa las columnas transformadas por la variable original (para SHAP y coeficientes)."""
    for pref, nombre in [("txt__", "Objeto (texto)"), ("num__log_valor_smmlv", "Valor (salarios mínimos)"),
                         ("cat__modalidad_grupo", "Modalidad"),
                         ("cat__tipo_contratista", "Tipo de contratista"),
                         ("cat__tipo_", "Tipo de contrato"),
                         ("cat__causal", "Causal"), ("cat__sector", "Sector"),
                         ("cat__origen_primero", "Origen de los recursos (primer registro)"),
                         ("cat__mes_firma", "Mes de firma")]:
        if col.startswith(pref):
            return nombre
    return col
