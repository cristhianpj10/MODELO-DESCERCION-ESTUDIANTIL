"""Comparaciones estadísticas por bloques de departamento."""
from __future__ import annotations

import numpy as np
from scipy.stats import wilcoxon
from sklearn.metrics import average_precision_score

from config import ALPHA, N_BOOTSTRAP


def auc_pr_by_department(y, score, departments) -> dict:
    y, score, departments = map(np.asarray, (y, score, departments))
    out = {}
    for d in np.unique(departments):
        m = departments == d
        if y[m].sum() > 0:
            out[d] = float(average_precision_score(y[m], score[m]))
    return out


def bootstrap_diff_ci(y, score_a, score_b, departments, n_boot: int = N_BOOTSTRAP,
                      alpha: float = ALPHA, seed: int = 0) -> dict:
    """IC por bootstrap de departamentos para AUC-PR(A) - AUC-PR(B)."""
    rng = np.random.default_rng(seed)
    y, score_a, score_b, departments = map(np.asarray, (y, score_a, score_b, departments))
    deps = np.unique(departments)
    idx = {d: np.where(departments == d)[0] for d in deps}
    diffs = []
    for _ in range(n_boot):
        sample = rng.choice(deps, size=len(deps), replace=True)
        rows = np.concatenate([idx[d] for d in sample])
        if y[rows].sum() == 0:
            continue
        diffs.append(average_precision_score(y[rows], score_a[rows])
                     - average_precision_score(y[rows], score_b[rows]))
    diffs = np.array(diffs)
    lo, hi = np.quantile(diffs, [alpha / 2, 1 - alpha / 2])
    point = average_precision_score(y, score_a) - average_precision_score(y, score_b)
    return {"diferencia": float(point), "ic_inferior": float(lo), "ic_superior": float(hi),
            "excluye_cero": bool(lo > 0 or hi < 0)}


def wilcoxon_by_department(y, score_a, score_b, departments) -> dict:
    a = auc_pr_by_department(y, score_a, departments)
    b = auc_pr_by_department(y, score_b, departments)
    common = sorted(set(a) & set(b))
    if len(common) < 6:
        return {"n_departamentos": len(common), "p_valor": float("nan")}
    stat = wilcoxon([a[d] for d in common], [b[d] for d in common])
    return {"n_departamentos": len(common), "p_valor": float(stat.pvalue)}


def holm_correction(p_values: list[float]) -> list[float]:
    """Valores p ajustados por Holm (para varias comparaciones)."""
    p = np.asarray(p_values, dtype=float)
    order = np.argsort(p)
    m = len(p)
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj.tolist()
