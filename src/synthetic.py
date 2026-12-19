"""Datos sintéticos SOLO para probar que el código corre. No son resultados del estudio."""
from __future__ import annotations

import numpy as np
import pandas as pd


def make_synthetic_raw(n_districts: int = 300, years=range(2015, 2025), seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    deps = [f"DEP{i:02d}" for i in range(25)]
    base = rng.beta(2, 30, n_districts)
    ruralidad = rng.uniform(0, 1, n_districts)
    dep_of = rng.choice(deps, n_districts)
    rows = []
    for d in range(n_districts):
        for nivel in ("primaria", "secundaria"):
            for y in years:
                matricula = int(rng.integers(40, 2000))
                p = np.clip(base[d] + 0.03 * ruralidad[d] + rng.normal(0, 0.005), 0.001, 0.5)
                rows.append({
                    "ubigeo": f"{d:06d}", "departamento": dep_of[d], "anio": y, "nivel": nivel,
                    "matricula": matricula, "retirados": int(rng.binomial(matricula, p)),
                    "ruralidad": ruralidad[d],
                })
    return pd.DataFrame(rows)
