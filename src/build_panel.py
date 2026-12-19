"""Construcción del panel distrito-año-nivel sin fuga de información.

Entrada: tabla armonizada con las columnas de data/README.md.
Todos los predictores se construyen con información hasta t-1 (rezagos).
"""
from __future__ import annotations

import pandas as pd

from config import HIGH_RISK_QUANTILE, PANDEMIC_YEARS, TARGET_CLASS, TARGET_RATE

REQUIRED = ["ubigeo", "departamento", "anio", "nivel", "matricula", "retirados"]
CONTEXT_COLS = ["ruralidad", "pobreza", "lengua", "region_natural"]


def add_target(df: pd.DataFrame, min_matricula: int | None = None) -> pd.DataFrame:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Faltan columnas: {missing}")
    out = df.copy()
    if min_matricula is not None:
        out = out[out["matricula"] >= min_matricula]
    out = out[out["matricula"] > 0]
    out[TARGET_RATE] = out["retirados"] / out["matricula"]
    return out


def add_high_risk(df: pd.DataFrame, quantile: float = HIGH_RISK_QUANTILE) -> pd.DataFrame:
    """alto_riesgo = 1 si la tasa está en el cuantil superior del año y el nivel."""
    out = df.copy()
    cut = out.groupby(["anio", "nivel"])[TARGET_RATE].transform(lambda s: s.quantile(quantile))
    out[TARGET_CLASS] = (out[TARGET_RATE] >= cut).astype(int)
    return out


def add_lags(df: pd.DataFrame, cols=(TARGET_RATE, "matricula"), lags=(1, 2)) -> pd.DataFrame:
    """Rezagos por distrito y nivel. Se asume una fila por distrito-año-nivel."""
    out = df.sort_values(["ubigeo", "nivel", "anio"]).copy()
    g = out.groupby(["ubigeo", "nivel"])
    for c in cols:
        for k in lags:
            out[f"{c}_lag{k}"] = g[c].shift(k)
    return out


def add_pandemic_flag(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["pandemia"] = out["anio"].isin(PANDEMIC_YEARS).astype(int)
    return out


def feature_columns(df: pd.DataFrame) -> list[str]:
    """Solo rezagos, marca de pandemia y variables de contexto. Nunca el año objetivo."""
    lag_cols = [c for c in df.columns if "_lag" in c]
    ctx = [c for c in CONTEXT_COLS if c in df.columns]
    return lag_cols + ["pandemia"] + ctx


def build_panel(raw: pd.DataFrame, min_matricula: int | None = None) -> pd.DataFrame:
    df = add_target(raw, min_matricula)
    df = add_high_risk(df)
    df = add_lags(df)
    df = add_pandemic_flag(df)
    return df.dropna(subset=[f"{TARGET_RATE}_lag1"]).reset_index(drop=True)
