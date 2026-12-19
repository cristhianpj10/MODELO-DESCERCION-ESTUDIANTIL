"""Experimento completo: partición, modelos, métricas y comparación.

Por defecto evalúa en VALIDACIÓN. La evaluación en prueba requiere --final y debe hacerse una sola vez.
Con --synthetic usa datos sintéticos solo para verificar que el código corre.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from build_panel import build_panel, feature_columns
from config import SEEDS, TARGET_CLASS, TARGET_RATE
from evaluate import evaluate_scores
from models import PersistenceModel, make_base_models, make_stacking
from splits import temporal_split
from stats_analysis import bootstrap_diff_ci

ROOT = Path(__file__).resolve().parents[1]


def load_panel(synthetic: bool) -> pd.DataFrame:
    if synthetic:
        from synthetic import make_synthetic_raw

        return build_panel(make_synthetic_raw())
    path = ROOT / "data" / "processed" / "panel.parquet"
    if not path.exists():
        raise SystemExit(f"No existe {path}. Construye el panel (ver data/README.md) o usa --synthetic.")
    return pd.read_parquet(path)


def scores(model, X):
    return model.predict_proba(X)[:, 1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test-year", type=int, default=2023)
    ap.add_argument("--nivel", default="secundaria")
    ap.add_argument("--seed", type=int, default=SEEDS[0])
    ap.add_argument("--final", action="store_true", help="evaluar en prueba (una sola vez)")
    ap.add_argument("--synthetic", action="store_true")
    args = ap.parse_args()

    df = load_panel(args.synthetic)
    df = df[df["nivel"] == args.nivel]
    train, valid, test = temporal_split(df, args.test_year)
    eval_df = test if args.final else valid
    feats = feature_columns(df)

    Xtr, ytr = train[feats], train[TARGET_CLASS]
    Xev, yev = eval_df[feats], eval_df[TARGET_CLASS]

    fitted = {}
    persistence = PersistenceModel().fit(Xtr)
    fitted["persistencia"] = persistence
    for name, m in make_base_models(args.seed).items():
        fitted[name] = m.fit(Xtr, ytr)
    fitted["stacking"] = make_stacking(Xtr, train["departamento"], args.seed).fit(Xtr, ytr)

    results, all_scores = {}, {}
    for name, m in fitted.items():
        s = scores(m, Xev)
        all_scores[name] = s
        results[name] = evaluate_scores(yev, s, eval_df[TARGET_RATE])

    individuals = ["lasso", "cart", "xgboost", "lightgbm"]
    best = max(individuals, key=lambda n: results[n]["auc_pr"])
    comparison = bootstrap_diff_ci(yev, all_scores["stacking"], all_scores[best],
                                   eval_df["departamento"], n_boot=200, seed=args.seed)
    out = {"particion_evaluada": "prueba" if args.final else "validacion", "sintetico": args.synthetic,
           "mejor_individual": best, "stacking_vs_mejor_individual": comparison, "metricas": results}
    print(json.dumps(out, indent=2, ensure_ascii=False))

    if not args.synthetic:
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results" / f"metricas_{args.nivel}_{args.test_year}_{out['particion_evaluada']}.json").write_text(
            json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
