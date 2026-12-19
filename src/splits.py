"""Partición temporal sin traslape y validación por bloques de departamento."""
from __future__ import annotations

import pandas as pd
from sklearn.model_selection import GroupKFold

from config import EXCLUDED_TEST_YEARS, N_DEPARTMENT_FOLDS


def temporal_split(df: pd.DataFrame, test_year: int):
    """Entrenamiento hasta T-2, validación en T-1 y prueba en T."""
    if test_year in EXCLUDED_TEST_YEARS:
        raise ValueError(f"{test_year} no puede ser año de prueba (efecto de la pandemia).")
    train = df[df["anio"] <= test_year - 2]
    valid = df[df["anio"] == test_year - 1]
    test = df[df["anio"] == test_year]
    if train.empty or valid.empty or test.empty:
        raise ValueError("Alguna partición quedó vacía: revisa los años disponibles.")
    return train, valid, test


def department_folds(df: pd.DataFrame, n_splits: int = N_DEPARTMENT_FOLDS):
    """Pliegues donde un departamento nunca aparece en entrenamiento y validación a la vez."""
    n_groups = df["departamento"].nunique()
    gkf = GroupKFold(n_splits=min(n_splits, n_groups))
    return list(gkf.split(df, groups=df["departamento"]))
