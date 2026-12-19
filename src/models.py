"""Modelos: persistencia, Lasso, CART, XGBoost, LightGBM y stacking."""
from __future__ import annotations

import numpy as np
from lightgbm import LGBMClassifier
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import StackingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from config import N_DEPARTMENT_FOLDS


class PersistenceModel(BaseEstimator, ClassifierMixin):
    """Puntaje de riesgo = tasa de retiro del año anterior (comparador)."""

    def __init__(self, column: str = "tasa_retiro_lag1"):
        self.column = column

    def fit(self, X, y=None):
        self.classes_ = np.array([0, 1])
        self.min_ = float(X[self.column].min())
        self.max_ = float(X[self.column].max())
        return self

    def predict_proba(self, X):
        span = (self.max_ - self.min_) or 1.0
        p = ((X[self.column].to_numpy() - self.min_) / span).clip(0, 1)
        return np.column_stack([1 - p, p])


def make_base_models(seed: int = 0) -> dict:
    lasso = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(penalty="l1", solver="liblinear", C=1.0, random_state=seed),
    )
    cart = make_pipeline(
        SimpleImputer(strategy="median"),
        DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=seed),
    )
    xgb = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05,
                        subsample=0.8, eval_metric="logloss", random_state=seed, n_jobs=2)
    lgbm = LGBMClassifier(n_estimators=300, num_leaves=31, learning_rate=0.05,
                          random_state=seed, n_jobs=2, verbose=-1)
    return {"lasso": lasso, "cart": cart, "xgboost": xgb, "lightgbm": lgbm}


def make_stacking(X, groups, seed: int = 0) -> StackingClassifier:
    """Metamodelo logístico entrenado con predicciones fuera de muestra por bloques de departamento."""
    base = make_base_models(seed)
    n_groups = len(set(groups))
    cv = list(GroupKFold(n_splits=min(N_DEPARTMENT_FOLDS, n_groups)).split(X, groups=groups))
    return StackingClassifier(
        estimators=list(base.items()),
        final_estimator=LogisticRegression(max_iter=1000, random_state=seed),
        cv=cv,
        stack_method="predict_proba",
        n_jobs=1,
    )
