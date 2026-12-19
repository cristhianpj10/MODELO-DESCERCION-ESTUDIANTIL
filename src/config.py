"""Constantes del estudio. Los valores marcados como propuesta deben validarse con el asesor."""

SEEDS = [0, 1, 2, 3, 4]            # propuesta
N_BOOTSTRAP = 2000                 # propuesta
ALPHA = 0.05
HIGH_RISK_QUANTILE = 0.80          # quintil superior; sensibilidad: 0.90
TOP_K = 0.10                       # recall en el 10 % de mayor riesgo
EXCLUDED_TEST_YEARS = {2020, 2021}
PANDEMIC_YEARS = {2020, 2021}
N_DEPARTMENT_FOLDS = 5
DELTA_AUC_PR_THRESHOLD = 0.02      # propuesta
RECALL_GAP_THRESHOLD = 0.10        # propuesta

ID_COLS = ["ubigeo", "departamento", "anio", "nivel"]
TARGET_RATE = "tasa_retiro"
TARGET_CLASS = "alto_riesgo"
