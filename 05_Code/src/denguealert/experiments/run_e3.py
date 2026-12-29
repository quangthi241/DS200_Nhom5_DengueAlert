"""E3 — chuyển giao liên quốc gia (spec §6, RQ2).

  T0 zero-shot, T1 fine-tune, T2 gộp có trọng số (w ∈ pooled_weights), × nguồn a/b/c, × seed.
  Đường cong hiệu quả dữ liệu: M1 và T1 (nguồn --curve-source) với k năm train gần nhất của đích.
  Lưu mô hình T1 (seed 0) cho streaming: models/T1_{source}_h{h}.txt + cols.json

CLI:  python -m denguealert.experiments.run_e3 [--groups a b c] [--curve-source b] [--skip-curve]
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from ..config import load_config, path
from ..evaluation.metrics import choose_taus
from ..models import gbm
from .common import by_horizon, load_features, pred_frame, targets, write_preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--features", default="features.parquet")
    ap.add_argument("--groups", nargs="+", default=["a", "b", "c"])
    ap.add_argument("--curve-source", default="b")
    ap.add_argument("--skip-curve", action="store_true")
    ap.add_argument("--seeds", nargs="+", type=int)
    a = ap.parse_args()
    cfg = load_config(a.config)
    ex, P = cfg["experiments"], cfg["lightgbm"]
    seeds = a.seeds or ex["seeds"]
    f = load_features(cfg, a.features)
    tg = f[f["country"].isin(targets(cfg))]
    train_end = cfg["splits"]["target"]["train"][1]
    mdir = path(cfg, "models", mkdir=True)
    mdir.mkdir(parents=True, exist_ok=True)

    for grp in a.groups:
        src_c = cfg["countries"]["source_groups"][grp]
        src = f[f["country"].isin(src_c)]
        if src.empty:
            print(f"[E3] nguồn {grp}: không có dữ liệu ({src_c}), bỏ qua")
            continue
        for seed in seeds:
            out = {"T0": [], "T1": [], "T2": [], "M1k": [], "T1k": []}
            for h, sh in by_horizon(src):
                s_tr, s_va = sh[sh["split"] == "train"], sh[sh["split"] == "val"]
                th = tg[tg["horizon"] == h]
                cols = gbm.common_columns(s_tr, th)
                t0 = gbm.fit_t0(s_tr, s_va, cols, P, seed)
                if seed == seeds[0]:
                    t0.save_model(str(mdir / f"T0_{grp}_h{h}.txt"))
                for iso, g in th.groupby("country"):
                    tr, va = g[g["split"] == "train"], g[g["split"] == "val"]
                    ev = g[g["split"].isin(["val", "test"])]
                    out["T0"].append(pred_frame(ev, gbm.predict(t0, ev, cols), "T0", "E3", seed, grp))
                    if tr["y"].nunique() < 2:
                        continue
                    t1 = gbm.fit_t1(t0, tr, va, cols, P, seed, P["learning_rate"] * ex["finetune_lr_factor"], ex["finetune_rounds"])
                    out["T1"].append(pred_frame(ev, gbm.predict(t1, ev, cols), "T1", "E3", seed, grp))
                    if seed == seeds[0] and iso in cfg["countries"]["target_main"]:
                        t1.save_model(str(mdir / f"T1_{grp}_h{h}.txt"))
                        (mdir / f"cols_T1_{grp}.json").write_text(json.dumps(cols))
                        (mdir / "cols.json").write_text(json.dumps(cols))
                    for w in ex["pooled_weights"]:
                        t2 = gbm.fit_t2(s_tr, tr, va, cols, P, seed, w)
                        out["T2"].append(pred_frame(ev, gbm.predict(t2, ev, cols), f"T2w{w}", "E3", seed, grp))
                    if a.skip_curve or grp != a.curve_source:
                        continue
                    for k in ex["k_years"]:
                        yr = pd.to_datetime(tr["target_month"]).dt.year
                        trk = tr[yr > train_end - k]
                        if trk["y"].nunique() < 2:
                            continue
                        m1 = gbm.fit_m1(trk, va, cols, P, seed)
                        out["M1k"].append(pred_frame(ev, gbm.predict(m1, ev, cols), "M1", "E3curve", seed, "-", k))
                        t1k = gbm.fit_t1(t0, trk, va, cols, P, seed, P["learning_rate"] * ex["finetune_lr_factor"], ex["finetune_rounds"])
                        out["T1k"].append(pred_frame(ev, gbm.predict(t1k, ev, cols), "T1", "E3curve", seed, grp, k))
            for m, parts in out.items():
                if parts:
                    write_preds(cfg, pd.concat(parts, ignore_index=True), "E3", m, grp, seed)
            if seed == seeds[0] and out["T1"]:
                t1 = pd.concat(out["T1"], ignore_index=True)
                v = t1[t1["country"].isin(cfg["countries"]["target_main"]) & (t1["split"] == "val")]
                if len(v):   # ngưỡng τ_h chọn trên VAL, dùng cho streaming/dashboard
                    (mdir / f"taus_T1_{grp}.json").write_text(json.dumps(choose_taus(v)))
            print(f"[E3] nguồn {grp} seed {seed} xong")


if __name__ == "__main__":
    main()
