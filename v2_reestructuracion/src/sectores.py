"""
Clasificación sectorial por reglas sobre el texto normalizado del objeto
(minúsculas, sin tildes). Observación 1.5 del director:

- Todas las expresiones usan límites de palabra (\\b), para que "tic" no
  capture "justicia" ni "logística", ni "via" capture "viabilidad".
- El orden de evaluación es explícito: el primer sector que coincide se queda
  con el contrato. Va de lo más específico (crédito público) a lo más general.
- Lo que ninguna regla clasifica queda en una categoría residual que se
  reporta como tal y no como un sector.
"""
import re

RESIDUAL = "Sin clasificar (residual)"

# (sector, patrón). El orden de la lista ES el orden de prioridad.
REGLAS_SECTOR = [
    ("Hacienda y crédito público",
     r"\b(emprestitos?|pignoracion\w*|deuda publica|credito publico|tasa compensada)\b"),
    ("Agua potable y saneamiento",
     r"\b(acueductos?|alcantarillados?|agua potable|saneamiento|drenajes?|canal(es)?|"
     r"residuos solidos|aseo|sumideros?|aguas lluvias|pluvial(es)?)\b"),
    ("Salud",
     r"\b(salud|hospital(es|ario)?|medicamentos?|medic(o|os|a|as|ina)|vacunacion|vacunas?|"
     r"vectores?|epidemiologic\w*|ambulancias?|clinic\w*|covid|bioseguridad|enfermeri\w*)\b"),
    ("Educación",
     r"\b(educacion|educativ\w*|colegios?|escuelas?|escolar(es)?|docentes?|pae|"
     r"aulas?|simat|pedagogic\w*|universidad\w*|alfabetizacion)\b"),
    ("Deporte y recreación",
     r"\b(deportes?|deportiv\w*|recreacion|recreativ\w*|canchas?|estadios?|"
     r"actividad fisica|gimnasios?|intercolegiados)\b"),
    ("Cultura",
     r"\b(cultura|cultural(es)?|artistic\w*|patrimonio|bibliotecas?|museos?|"
     r"folclor\w*|teatro|conciertos?|banda municipal)\b"),
    ("Transporte y movilidad",
     r"\b(transporte|transito|vias?|vial(es)?|pavimentacion|pavimento|malla vial|"
     r"puentes?|semaforizacion|semaforos?|movilidad|peatonal(es)?|senalizacion|"
     r"placa huella|terminal|paraderos?)\b"),
    ("Ciencia, tecnología e información",
     r"\b(ciencia|tecnologia|tecnologic\w*|innovacion|conectividad|software|"
     r"sistemas? de informacion|plataforma tecnologica|hardware|telecomunicaciones|tics?)\b"),
    ("Agropecuario y desarrollo rural",
     r"\b(agricola\w*|agropecuari\w*|agricultura|rural(es)?|pesca|piscicola|ganader\w*|"
     r"cadenas productivas|campesin\w*|siembras?)\b"),
]
_COMPILADAS = [(s, re.compile(p)) for s, p in REGLAS_SECTOR]


def clasificar_sector(objeto_norm, tipo=None):
    """Devuelve el primer sector cuyo patrón aparece en el objeto normalizado."""
    if tipo == "Operaciones de crédito público":
        return "Hacienda y crédito público"
    for sector, patron in _COMPILADAS:
        if patron.search(objeto_norm or ""):
            return sector
    return RESIDUAL


def termino_que_clasifica(objeto_norm, tipo=None):
    """Para auditoría: qué palabra hizo que el contrato quedara en su sector."""
    if tipo == "Operaciones de crédito público":
        return "tipo de contrato"
    for sector, patron in _COMPILADAS:
        m = patron.search(objeto_norm or "")
        if m:
            return m.group(0)
    return None
