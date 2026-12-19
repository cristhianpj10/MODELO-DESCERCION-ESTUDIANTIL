# Framework de ensamble de Machine Learning e IA explicable para estimar el riesgo de deserción escolar a nivel distrital en el Perú

> **Estado: en desarrollo.** El repositorio contiene el diseño del estudio, la documentación y el código base. **Aún no hay resultados experimentales.** Los umbrales indicados son propuestas por validar con el asesor.

**Autor:** Cristhian [APELLIDOS] · Maestría en Inteligencia Artificial, Universidad Nacional Mayor de San Marcos (UNMSM), Lima, Perú · Seminario de Investigación 2026

## Tabla de contenido

1. [Resumen](#resumen)
2. [Diseño del estudio](#diseño-del-estudio)
3. [Datos](#datos)
4. [Protocolo y pruebas estadísticas](#protocolo-y-pruebas-estadísticas)
5. [Hipótesis](#hipótesis)
6. [Resultados](#resultados)
7. [Instalación](#instalación)
8. [Uso](#uso)
9. [Estructura del repositorio](#estructura-del-repositorio)
10. [Ética y gobernanza de datos](#ética-y-gobernanza-de-datos)
11. [Licencia](#licencia)
12. [Cita](#cita)

## Resumen

El sistema Alerta Escuela del Ministerio de Educación estima el riesgo de deserción por estudiante con datos nominales que no son públicos, por lo que sus resultados no pueden reproducirse. Este proyecto estima el riesgo **por distrito, año y nivel** (primaria y secundaria) con datos administrativos abiertos del Censo Educativo (ESCALE, Minedu).

Se comparan una línea de persistencia, Lasso, CART, XGBoost, LightGBM y un ensamble por **stacking**, con partición temporal sin traslape, validación por bloques de departamento y controles contra la fuga de información. Las predicciones se explican con **SHAP**, de forma global y por grupo territorial.

## Diseño del estudio

| Modelo | Rol |
| --- | --- |
| Persistencia (tasa del año anterior) | Comparador |
| Lasso (regresión logística penalizada) | Línea base |
| CART | Línea base |
| XGBoost | Modelo individual |
| LightGBM | Modelo individual |
| Stacking (base: Lasso, CART, XGBoost, LightGBM; metamodelo: regresión logística) | Framework propuesto |

- **Unidad de análisis:** distrito × año × nivel educativo.
- **Variable objetivo:** `tasa_retiro = retirados / matrícula total`. La clase `alto_riesgo` es el quintil superior por año y nivel (sensibilidad con el percentil 90).
- **Predictores:** solo información hasta *t-1* (tasas de retiro previas, matrícula, ruralidad, pobreza distrital, lengua, territorio, marca de pandemia).
- **Métricas:** AUC-PR, recall en el 10 % de mayor riesgo, Brier y Spearman. SHAP medio absoluto para la explicación.

## Datos

- **Fuente:** Censo Educativo (ESCALE, Minedu), de acceso abierto, complementado con variables territoriales.
- Los datos **no se redistribuyen** en este repositorio. Se descargan según [`data/README.md`](data/README.md).
- **Verificado con el año 2023:** las bases abiertas permiten calcular retirados y matrícula por distrito y nivel (primaria y secundaria). Falta descargar los demás años (2015–2024). Detalle y limitaciones en [`data/README.md`](data/README.md).

## Protocolo y pruebas estadísticas

| Aspecto | Decisión |
| --- | --- |
| Partición | Entrenamiento hasta T-2, validación en T-1 y prueba en T. 2020 y 2021 no se usan como año de prueba. |
| Validación interna | Validación cruzada por bloques de departamento (`GroupKFold`, 5 pliegues). |
| Fuga de información | Imputación y escalado ajustados solo con entrenamiento. El conjunto de prueba se usa una sola vez (`--final`). |
| Comparación por pares | Diferencia de AUC-PR con IC 95 % por bootstrap de departamentos (2 000 remuestreos, propuesta) y prueba de Wilcoxon pareada. |
| Comparación global | Friedman con post hoc de Nemenyi. |
| Nivel | α = 0,05 con corrección de Holm. |
| Semillas | Cinco semillas fijas en [`src/config.py`](src/config.py) (propuesta). |

## Hipótesis

| Código | Hipótesis | Criterio propuesto |
| --- | --- | --- |
| HG | El stacking alcanza un AUC-PR mayor que el mejor modelo individual. | Diferencia ≥ 0,02 con IC 95 % que excluya cero |
| P1 | El panel con predictores hasta t-1 permite reconstruir cada cifra y evita la fuga. | 5 de 5 criterios de calidad |
| HE1 | Al menos un modelo de boosting supera a la persistencia. | IC 95 % que excluya cero, con Holm |
| HE2 | El stacking no empeora la calibración (Brier). | Brier ≤ mejor individual |
| HE3 | Retiro previo y ruralidad están entre las diez variables de mayor SHAP medio. | Posición en el ranking |
| HE4 | La brecha de recall entre grupos territoriales es pequeña. | Brecha ≤ 0,10 |

## Resultados

Pendientes. Se publicarán en `results/` cuando se construya el panel y se ejecuten los experimentos.

## Instalación

```bash
git clone https://github.com/cristhianpj10/MODELO-DESCERCION-ESTUDIANTIL.git
cd MODELO-DESCERCION-ESTUDIANTIL
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

```bash
# 1) Ver cómo obtener los datos del Censo Educativo
python src/download_censo.py

# 1b) Con los archivos Resultados_AAAA en data/raw, construir el panel real
python src/load_censo.py --raw data/raw --out data/processed/panel_raw.parquet

# 2) Prueba de humo con datos sintéticos (NO son resultados del estudio)
python src/run_experiment.py --synthetic

# 3) Con el panel real (data/processed/panel.parquet), evaluando en validación
python src/run_experiment.py --test-year 2023 --nivel secundaria

# 4) Evaluación final en prueba (una sola vez)
python src/run_experiment.py --test-year 2023 --nivel secundaria --final

# Pruebas automáticas
pytest -q
```

## Estructura del repositorio

```
.
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── configs/
│   └── config.yaml          # parámetros del estudio (propuestas por validar)
├── data/
│   ├── README.md            # cómo obtener los datos
│   ├── raw/                 # descargas del Censo Educativo (no se versionan)
│   └── processed/           # panel distrito-año-nivel (no se versiona)
├── docs/                    # laboratorios, tesis y paper (borradores)
├── src/
│   ├── config.py
│   ├── download_censo.py
│   ├── load_censo.py        # lee Resultados_AAAA.dbf reales y arma distrito-año-nivel
│   ├── build_panel.py       # tasa de retiro, rezagos, alto riesgo
│   ├── splits.py            # partición temporal y bloques por departamento
│   ├── models.py            # persistencia, Lasso, CART, XGBoost, LightGBM, stacking
│   ├── evaluate.py          # AUC-PR, recall@10 %, Brier, Spearman
│   ├── stats_analysis.py    # bootstrap por departamento, Wilcoxon
│   ├── explain.py           # SHAP
│   ├── synthetic.py         # datos sintéticos solo para pruebas
│   └── run_experiment.py
├── tests/
│   └── test_pipeline.py
├── notebooks/
└── results/                 # se llenará con los experimentos reales
```

## Ética y gobernanza de datos

Se usan datos agregados y abiertos por distrito. No se trabaja con información de estudiantes individuales. El riesgo estimado describe territorios y no debe usarse para etiquetar a personas. Las explicaciones con SHAP describen el comportamiento del modelo y no establecen causalidad.

## Licencia

Código bajo licencia MIT (ver [`LICENSE`](LICENSE)). Los datos del Censo Educativo mantienen las condiciones de su fuente original.

## Cita

```bibtex
@misc{cristhian2026desercion,
  author = {Cristhian [APELLIDOS]},
  title  = {Framework de ensamble de Machine Learning e IA explicable para estimar el riesgo de deserción escolar a nivel distrital en el Perú},
  year   = {2026},
  note   = {Seminario de Investigación, Maestría en Inteligencia Artificial, UNMSM},
  url    = {https://github.com/cristhianpj10/MODELO-DESCERCION-ESTUDIANTIL}
}
```
