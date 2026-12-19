"""Explicabilidad con SHAP (modelos de árboles)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def mean_abs_shap(model, X: pd.DataFrame) -> pd.Series:
    """SHAP medio absoluto por variable. Requiere un modelo de árboles (XGBoost o LightGBM)."""
    import shap

    explainer = shap.TreeExplainer(model)
    values = explainer.shap_values(X)
    if isinstance(values, list):  # algunas versiones devuelven una lista por clase
        values = values[-1]
    values = np.asarray(values)
    if values.ndim == 3:
        values = values[..., -1]
    return pd.Series(np.abs(values).mean(axis=0), index=X.columns).sort_values(ascending=False)


def mean_abs_shap_by_group(model, X: pd.DataFrame, groups: pd.Series) -> pd.DataFrame:
    """SHAP medio absoluto por grupo territorial."""
    out = {g: mean_abs_shap(model, X[groups == g]) for g in groups.unique() if (groups == g).sum() > 5}
    return pd.DataFrame(out)
