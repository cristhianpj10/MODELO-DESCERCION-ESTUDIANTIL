"""Métricas: AUC-PR, recall en el top-k, Brier y Spearman."""
from __future__ import annotations

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, brier_score_loss


def recall_at_top_k(y_true, score, k: float = 0.10) -> float:
    """Fracción de positivos reales que quedan en el k % con mayor puntaje."""
    y_true = np.asarray(y_true)
    score = np.asarray(score)
    n_top = max(1, int(round(len(score) * k)))
    top = np.argsort(-score)[:n_top]
    positives = y_true.sum()
    return float(y_true[top].sum() / positives) if positives else float("nan")


def evaluate_scores(y_true, score, rate_true=None, k: float = 0.10) -> dict:
    out = {
        "auc_pr": float(average_precision_score(y_true, score)),
        "recall_top_k": recall_at_top_k(y_true, score, k),
        "brier": float(brier_score_loss(y_true, np.clip(score, 0, 1))),
    }
    if rate_true is not None:
        out["spearman"] = float(spearmanr(rate_true, score).statistic)
    return out


def recall_gap_by_group(y_true, score, groups, k: float = 0.10) -> dict:
    """Recall en el top-k por grupo territorial y brecha máxima."""
    y_true, score, groups = map(np.asarray, (y_true, score, groups))
    recalls = {g: recall_at_top_k(y_true[groups == g], score[groups == g], k)
               for g in np.unique(groups)}
    vals = [v for v in recalls.values() if not np.isnan(v)]
    return {"por_grupo": recalls, "brecha": float(max(vals) - min(vals)) if vals else float("nan")}
