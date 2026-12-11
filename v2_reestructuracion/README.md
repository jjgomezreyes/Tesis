# Sistema Predictivo e Interpretable (XAI) SECOP — versión reestructurada

Trabajo de grado de la Maestría en Ciencia de Datos (Universidad Santo Tomás).
Contratación pública de la Alcaldía de Montería, 2012–2025.

Esta carpeta es una versión **reorganizada desde cero** del flujo de datos, los modelos, el tablero y el
documento, para atender las observaciones del director del 1 de diciembre de 2026
(`notebooks/RESPUESTA ASESOR/Observaciones_ronda1.pdf`). No modifica nada fuera de ella: los cuadernos
anteriores siguen en `../notebooks/` para consulta.

## Cómo está organizada

```
v2_reestructuracion/
├── ejecutar_todo.py      ← corre los 9 cuadernos en orden y compila el PDF
├── requirements.txt
├── src/                  ← funciones reutilizables (las usan todos los cuadernos)
│   ├── config.py         ← rutas, IPC, salario mínimo, fechas de la Ley de Garantías
│   ├── limpieza.py       ← carga y limpieza de las dos bases
│   ├── sectores.py       ← reglas de clasificación sectorial
│   ├── modelos.py        ← métricas y utilidades de los modelos
│   └── salidas.py        ← guarda tablas, figuras y cifras para el documento
├── notebooks/            ← 01 a 09, se ejecutan en orden
├── data/processed/       ← bases limpias (se generan con el cuaderno 01; no se suben)
├── outputs/
│   ├── tablas/           ← cada tabla en .csv (para revisar) y .tex (para el documento)
│   ├── figuras/          ← cada figura en .pdf (documento) y .png
│   └── cifras.json       ← cada cifra citada en el texto
├── tablero/tablero.html  ← tablero interactivo (se abre en cualquier navegador, sin internet)
└── latex/
    ├── main.tex          ← documento principal
    ├── capitulos/        ← un archivo por sección
    ├── cifras.tex        ← generado por los cuadernos: \cifra{nombre}
    └── main.pdf          ← documento compilado
```

**Regla del proyecto:** nadie escribe cifras a mano. Cada tabla, figura y número del documento sale de un
cuaderno. Si se corrige un dato, se vuelven a correr los cuadernos y el documento se actualiza solo.

## Las dos bases

La base de trabajo es `v2_reestructuracion/data/raw/BASE DE DATOS consolidada.xlsx`: la descarga original
(julio de 2026, que sigue sin cambios en `data/raw/BASE DE DATOS.xlsx` de la raíz) con las fechas de firma de
SECOP II corregidas, más los contratos de SECOP I de 2020 y de SECOP II de agosto a diciembre de 2025 (descargas de
diciembre de 2026).
La `Hoja1` viene de SIA Observa (Contraloría) y la suministró la Administración Municipal de Montería.

| Base | Hoja | Papel |
|---|---|---|
| Unificada (SECOP I + SECOP II, 2012–2025) | `Base_Unificada_2012_2025` | **Principal**: calidad, descriptivo, calendario político, atípicos, validador de modalidad |
| Ejecución (2016–2026) | `Hoja1` | **Complementaria**: solo el modelo de riesgo de adición y la medición de cobertura |

## Qué hace cada cuaderno

| Cuaderno | Qué hace | Tablas y figuras del documento |
|---|---|---|
| `01_limpieza` | Documenta la corrección de fechas de SECOP II (sobre la descarga original), deduplica con llave de contrato, lee los montos en texto, excluye filas que no son contratos, clasifica sectores, pasa a pesos de 2025, anonimiza proveedores | Tabla 2; anexo B |
| `02_cruce_cobertura` | Cruza las dos bases y detecta los meses sin cobertura | Tablas 5 y 6; figura 2 |
| `03_descriptivo` | Calidad de los datos (H1), contratación anual, modalidad, sectores, z-score sobre participación, concentración de proveedores | Tablas 4, 7, 8, 9 y 10; figuras 1, 3, 4, 5 y 6 |
| `04_calendario_politico` | Modelo binomial negativo (H2), episodio por episodio, días alrededor de cada ventana, mapa de calor | Tablas 11 y 12; figuras 7 y 8 |
| `05_atipicos` | IQR y z-score modificado sobre el logaritmo, por modalidad y tipo | Tabla 13; figura 9 |
| `06_modelo_adiciones` | Modelo de riesgo de adición con validación temporal (H3a) | Tablas 14 a 18; figuras 10 y 11 |
| `07_validador_modalidad` | Árbol de decisión validador de modalidad (H3b) | Tablas 19 y 20; figura 12; anexo C |
| `08_interpretabilidad` | Explicaciones globales y locales, SHAP, estabilidad | Tablas 21 y 22; figuras 13 y 14 |
| `09_tablero` | Genera `tablero/tablero.html` | — |

## Cómo correrlo

Desde esta carpeta, con Python 3.11 o superior:

```bash
pip install -r requirements.txt
python ejecutar_todo.py            # cuadernos + PDF (necesita LaTeX con latexmk)
python ejecutar_todo.py --sin-pdf  # solo los cuadernos
```

Toma unos dos minutos. Si no tienen LaTeX instalado, pueden subir la carpeta `latex/` junto con
`outputs/` a Overleaf: `main.tex` busca las figuras en `../outputs/figuras/` y las tablas en
`../outputs/tablas/`, así que hay que conservar esa estructura (o cambiar las rutas en `main.tex`).

## Pendientes del grupo

Quedan como trabajo futuro en el documento (no bloquean la entrega):

1. **Validar las reglas sectoriales**: llenar la columna `sector_correcto` en
   `outputs/tablas/muestra_validacion_sectores.csv` (285 contratos). El cuaderno 03 calcula la precisión.
2. **Leer los desacuerdos del validador**: llenar la columna `lectura` en
   `outputs/tablas/muestra_desacuerdos_validador.csv` (40 contratos).
3. **Presupuesto anual de Montería en salarios mínimos**, para fijar los umbrales legales de cuantía.
4. **Verificar el IPC** de `src/config.py` contra el anexo de series de empalme del DANE.

## Datos personales

Ninguna salida de esta carpeta (tablas, figuras, tablero, documento) contiene nombres ni documentos de
personas. El documento del proveedor se reemplaza por un identificador anonimizado. Las bases en `data/raw/` sí los tienen; por eso el
repositorio es privado.
