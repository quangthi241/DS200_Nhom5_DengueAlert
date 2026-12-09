"""E2 — M1 LightGBM trên đích, 3 seed (+ M2 GRU tùy chọn với --with-gru).

CLI:  python -m denguealert.experiments.run_e2 [--with-gru]
"""
from __future__ import annotations

import argparse

import pandas as pd

from ..config import load_config
from ..models import gbm
from .common import by_horizon, load_features, pred_frame, targets, write_preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--features", default="features.parquet")
    ap.add_argument("--with-gru", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    f = load_features(cfg, a.features)
    f = f[f["country"].isin(targets(cfg))]
    for seed in cfg["experiments"]["seeds"]:
        parts, gru_parts = [], []
        for iso, fc in f.groupby("country"):
            for h, g in by_horizon(fc):
                tr, va = g[g["split"] == "train"], g[g["split"] == "val"]
                ev = g[g["split"].isin(["val", "test"])]
                if tr["y"].nunique() < 2:
                    continue
                cols = gbm.common_columns(tr)
                m = gbm.fit_m1(tr, va, cols, cfg["lightgbm"], seed)
                parts.append(pred_frame(ev, gbm.predict(m, ev, cols), "M1", "E2", seed))
                if a.with_gru:
                    from ..models.gru import fit_predict_gru
                    (p,) = fit_predict_gru(tr, va, [ev], cols, seed)
                    gru_parts.append(pred_frame(ev, p, "M2", "E2", seed))
        if parts:
            write_preds(cfg, pd.concat(parts, ignore_index=True), "E2", "M1", seed=seed)
        if gru_parts:
            write_preds(cfg, pd.concat(gru_parts, ignore_index=True), "E2", "M2", seed=seed)
        print(f"[E2] seed {seed} xong")


if __name__ == "__main__":
    main()
