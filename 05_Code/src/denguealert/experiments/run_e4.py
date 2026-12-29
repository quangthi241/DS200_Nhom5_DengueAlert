"""E4 — ablation và giải thích (spec §8), M1 trên VIỆT NAM, seed 0, chỉ đánh giá trên VAL 2005–2006
(spec §12: E4 không bao giờ chạm test).

Biến thể (mỗi biến thể dựng lại feature store bằng bản pandas, dữ liệu đích nhỏ nên nhanh):
  full, no_climate, climate_ghcn, climate_power, climate_both,
  delay0, delay1, delay2, ksigma1.5, ksigma2.0, ksigma2.5, p75
+ SHAP của T1 (nguồn --shap-source, h=1) bằng pred_contrib của LightGBM
  -> outputs/e4/shap_t1_h1.csv (mean |SHAP| theo đặc trưng)

CLI:  python -m denguealert.experiments.run_e4 [--variants full no_climate ...] [--shap-source b]
"""
from __future__ import annotations

import argparse
import json

import lightgbm as lgb
import numpy as np
import pandas as pd

from .. import features as F
from ..climate import combine_sources
from ..config import load_config, path
from ..labels import labels_from_cfg
from ..models import gbm
from .common import assign_split, by_horizon, load_features, pred_frame, write_preds

ALL = ["full", "no_climate", "climate_ghcn", "climate_power", "climate_both",
       "delay0", "delay1", "delay2", "ksigma1.5", "ksigma2.0", "ksigma2.5", "p75"]


def _read(cfg, name):
    p = path(cfg, "processed", name)
    return pd.read_parquet(p) if p.exists() else None


def variant_features(cfg, v, monthly, labels, climate, ghcn, power, units):
    lab, clim, kw = labels, climate, {}
    if v == "no_climate":
        kw["use_climate"] = False
    elif v.startswith("climate_"):
        mode = v.split("_")[1]
        if (mode in ("ghcn", "both") and ghcn is None) or (mode in ("power", "both") and power is None):
            return None
        clim = combine_sources(ghcn, power, mode)
    elif v.startswith("delay"):
        kw["delay"] = int(v[5:])
    elif v.startswith("ksigma"):
        lab = labels_from_cfg(monthly, cfg, k_sigma=float(v[6:]))
    elif v == "p75":
        lab = labels_from_cfg(monthly, cfg, method="quantile", q=0.75)
    return F.from_cfg(cfg, lab, clim, units, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--variants", nargs="+", default=ALL)
    ap.add_argument("--shap-source", default="b")
    a = ap.parse_args()
    cfg = load_config(a.config)
    tg = cfg["countries"]["target_main"]          # spec §12: chỉ VN
    monthly = _read(cfg, "dengue_monthly.parquet")
    monthly = monthly[monthly["country"].isin(tg)]
    labels = _read(cfg, "labels.parquet")
    labels = labels[labels["country"].isin(tg)]
    climate = _read(cfg, "unit_climate_monthly.parquet")
    ghcn, power = _read(cfg, "unit_climate_monthly_ghcn.parquet"), _read(cfg, "unit_climate_monthly_power.parquet")
    units = _read(cfg, "units.parquet")
    for v in a.variants:
        f = variant_features(cfg, v, monthly, labels, climate, ghcn, power, units)
        if f is None:
            print(f"[E4] {v}: thiếu bảng khí hậu nguồn tương ứng, bỏ qua")
            continue
        f = assign_split(f, cfg)
        parts = []
        for iso, fc in f.groupby("country"):
            for h, g in by_horizon(fc):
                tr, va = g[g["split"] == "train"], g[g["split"] == "val"]
                if tr["y"].nunique() < 2 or va.empty:
                    continue
                cols = gbm.common_columns(tr)
                m = gbm.fit_m1(tr, va, cols, cfg["lightgbm"], 0)
                parts.append(pred_frame(va, gbm.predict(m, va, cols), f"M1|{v}", "E4", 0))
        if parts:
            write_preds(cfg, pd.concat(parts, ignore_index=True), "E4", f"M1-{v}")

    mfile = path(cfg, "models", f"T1_{a.shap_source}_h1.txt")
    if mfile.exists():
        booster = lgb.Booster(model_file=str(mfile))
        cols_p = path(cfg, "models", f"cols_T1_{a.shap_source}.json")
        if not cols_p.exists():
            cols_p = path(cfg, "models", "cols.json")
        cols = json.loads(cols_p.read_text())
        f = load_features(cfg)
        rows = f[(f["country"].isin(cfg["countries"]["target_main"])) & (f["horizon"] == 1) & (f["split"] == "val")]
        contrib = booster.predict(rows[cols], pred_contrib=True)[:, :-1]
        imp = pd.DataFrame({"feature": cols, "mean_abs_shap": np.abs(contrib).mean(axis=0)})
        out = path(cfg, "outputs", "e4", "shap_t1_h1.csv", mkdir=True)
        imp.sort_values("mean_abs_shap", ascending=False).to_csv(out, index=False)
        print(f"[E4] SHAP -> {out}")
    else:
        print(f"[E4] chưa có {mfile.name} (chạy E3 trước) -> bỏ qua SHAP")


if __name__ == "__main__":
    main()
