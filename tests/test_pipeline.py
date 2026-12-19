"""Pruebas de humo con datos sintéticos. No miden desempeño real."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from build_panel import build_panel, feature_columns  # noqa: E402
from evaluate import recall_at_top_k  # noqa: E402
from splits import department_folds, temporal_split  # noqa: E402
from stats_analysis import holm_correction  # noqa: E402
from synthetic import make_synthetic_raw  # noqa: E402


@pytest.fixture(scope="module")
def panel():
    return build_panel(make_synthetic_raw(n_districts=80))


def test_features_use_only_lags(panel):
    feats = feature_columns(panel)
    assert "tasa_retiro" not in feats and "retirados" not in feats
    assert all("_lag" in f or f in {"pandemia", "ruralidad"} for f in feats)


def test_high_risk_is_about_a_fifth(panel):
    share = panel["alto_riesgo"].mean()
    assert 0.15 < share < 0.30


def test_temporal_split_has_no_overlap(panel):
    train, valid, test = temporal_split(panel, 2023)
    assert train["anio"].max() <= 2021
    assert set(valid["anio"]) == {2022} and set(test["anio"]) == {2023}


def test_pandemic_year_cannot_be_test(panel):
    with pytest.raises(ValueError):
        temporal_split(panel, 2021)


def test_department_folds_do_not_mix_blocks(panel):
    for tr, va in department_folds(panel):
        assert not set(panel.iloc[tr]["departamento"]) & set(panel.iloc[va]["departamento"])


def test_recall_at_top_k_perfect_score():
    y = [1, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    s = [0.9, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1]
    assert recall_at_top_k(y, s, 0.10) == 1.0


def test_holm_is_monotone_and_bounded():
    adj = holm_correction([0.01, 0.04, 0.03])
    assert all(0 <= a <= 1 for a in adj)
    assert adj[0] <= adj[2] <= adj[1]
