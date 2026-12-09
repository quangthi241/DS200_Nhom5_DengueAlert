"""E1 — baseline B0, B1, B2 trên VN + đích phụ, h = 1..3 (spec §8).

CLI:  python -m denguealert.experiments.run_e1 [--features features.parquet]
"""
from __future__ import annotations

import argparse

import pandas as pd

from ..config import load_config
from ..models import baselines
from .common import by_horizon, load_features, pred_frame, targets, write_preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--features", default="features.parquet")
    a = ap.parse_args()
    cfg = load_config(a.config)
    d = cfg["forecast"]["delay"]
    f = load_features(cfg, a.features)
    f = f[f["country"].isin(targets(cfg))]
    out = {"B0": [], "B1": [], "B2": []}
    for iso, fc in f.groupby("country"):
        for h, g in by_horizon(fc):
            tr = g[g["split"] == "train"]
            ev = g[g["split"].isin(["val", "test"])]
            if tr.empty or ev.empty:
                continue
            out["B0"].append(pred_frame(ev, baselines.predict_b0(tr, ev), "B0", "E1"))
            out["B1"].append(pred_frame(ev, baselines.predict_b1(ev, d), "B1", "E1"))
            if tr["y"].nunique() > 1:
                (p,) = baselines.fit_predict_b2(tr, [ev])
                out["B2"].append(pred_frame(ev, p, "B2", "E1"))
        print(f"[E1] {iso} xong")
    for m, parts in out.items():
        if parts:
            write_preds(cfg, pd.concat(parts, ignore_index=True), "E1", m)


if __name__ == "__main__":
    main()
