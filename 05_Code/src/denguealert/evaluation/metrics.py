"""Chỉ số đánh giá — đúng spec §7.

Đầu vào chuẩn là bảng dự đoán (spec §8): unit_id, origin, horizon, target_month, y_true, p,
split, ... (+ onset_target). Mọi ngưỡng τ được chọn trên split val rồi áp lên split khác.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


# ---------------------------------------------------------------- chỉ số theo dòng
def pr_auc(y, p) -> float:
    y = np.asarray(y)
    return float(average_precision_score(y, p)) if 0 < y.sum() < len(y) else np.nan


def roc_auc(y, p) -> float:
    y = np.asarray(y)
    return float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else np.nan


def brier(y, p) -> float:
    return float(brier_score_loss(y, p)) if len(y) else np.nan


def brier_skill_score(y, p, p_ref) -> float:
    """Brier Skill Score: 1 - BS(p) / BS(p_ref) so với mô hình tham chiếu."""
    bs_ref = brier(y, p_ref)
    if np.isnan(bs_ref) or bs_ref == 0.0:
        return np.nan
    return float(1.0 - brier(y, p) / bs_ref)


def confusion(y, p, tau):
    y = np.asarray(y).astype(int)
    a = np.asarray(p) >= tau
    tp = int((a & (y == 1)).sum()); fp = int((a & (y == 0)).sum())
    fn = int((~a & (y == 1)).sum()); tn = int((~a & (y == 0)).sum())
    return tp, fp, fn, tn


def classification_at(y, p, tau) -> dict:
    """Chỉ số phân loại cấp dòng/tháng tại ngưỡng tau (đối chiếu EWARS/D-MOSS)."""
    tp, fp, fn, tn = confusion(y, p, tau)
    n = tp + fp + fn + tn
    sens = tp / (tp + fn) if (tp + fn) else 0.0
    spec = tn / (tn + fp) if (tn + fp) else 0.0
    ppv = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * ppv * sens / (ppv + sens) if (ppv + sens) else 0.0
    return {
        "sensitivity": sens,
        "specificity": spec,
        "ppv": ppv,
        "far": 1.0 - spec if (tn + fp) else 0.0,
        "accuracy": (tp + tn) / n if n else np.nan,
        "f1": f1,
    }


def f1_at(y, p, tau) -> dict:
    tp, fp, fn, _ = confusion(y, p, tau)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": prec, "recall": rec, "f1": f1}


def _candidates(p) -> np.ndarray:
    u = np.unique(np.asarray(p, dtype=float))
    return np.concatenate([u, [np.inf]]) if len(u) <= 2000 else np.concatenate(
        [np.quantile(u, np.linspace(0, 1, 2001)), [np.inf]])


def choose_threshold_f1(y, p) -> float:
    """τ tối đa F1 (chọn trên val). Hoà -> τ lớn hơn (ít cảnh báo hơn)."""
    best, best_t = -1.0, 0.5
    for t in _candidates(p):
        f = f1_at(y, p, t)["f1"]
        if f >= best:
            best, best_t = f, t
    return float(best_t)


def choose_threshold_youden(y, p) -> float:
    """τ tối đa chỉ số Youden J = TPR - FPR (chọn trên val). Hoà -> τ lớn hơn."""
    best, best_t = -2.0, 0.5
    for t in _candidates(p):
        st = classification_at(y, p, t)
        j = st["sensitivity"] - st["far"]
        if j >= best:
            best, best_t = j, t
    return float(best_t)


def choose_threshold_cost(y, p, ratio: float) -> float:
    """τ tối thiểu cost = ratio·FN + FP (ratio = C_miss/C_alarm)."""
    best, best_t = np.inf, 0.5
    for t in _candidates(p):
        _, fp, fn, _ = confusion(y, p, t)
        c = ratio * fn + fp
        if c < best:
            best, best_t = c, t
    return float(best_t)


# ---------------------------------------------------------------- chỉ số theo sự kiện
def unit_years(df: pd.DataFrame) -> int:
    return int(df.assign(_y=pd.to_datetime(df["target_month"]).dt.year)[["unit_id", "_y"]]
               .drop_duplicates().shape[0])


def lead_times(preds: pd.DataFrame, taus: dict[int, float]) -> pd.DataFrame:
    """Mỗi onset (unit, t0): lead = max{h : p[t0-h, h] >= τ_h}, 0 nếu bỏ lỡ.

    preds phải có onset_target. Chỉ xét onset có ít nhất một dòng dự báo trong preds.
    """
    d = preds.copy()
    d["target_month"] = pd.to_datetime(d["target_month"])
    ons = d.loc[d["onset_target"] == 1, ["unit_id", "target_month"]].drop_duplicates()
    if ons.empty:
        return pd.DataFrame(columns=["unit_id", "target_month", "lead"])
    tau = d["horizon"].astype(int).map(taus).astype(float).fillna(np.inf)
    d["alert"] = d["p"] >= tau
    hit = d[d["alert"]].groupby(["unit_id", "target_month"])["horizon"].max().rename("lead")
    out = ons.merge(hit.reset_index(), on=["unit_id", "target_month"], how="left")
    out["lead"] = out["lead"].fillna(0).astype(int)
    return out


def event_metrics(preds: pd.DataFrame, taus: dict[int, float], fa_horizon: int = 1) -> dict:
    lt = lead_times(preds, taus)
    sub = preds[preds["horizon"] == fa_horizon]
    _, fp, _, _ = confusion(sub["y_true"], sub["p"], taus.get(fa_horizon, np.inf))
    uy = unit_years(sub) if len(sub) else 0
    fa_any = np.nan
    if len(preds):
        d = preds.copy()
        d["target_month"] = pd.to_datetime(d["target_month"])
        tau_s = d["horizon"].astype(int).map(taus).astype(float).fillna(np.inf)
        d["alert"] = d["p"] >= tau_s
        any_fp = d.groupby(["unit_id", "target_month"], as_index=False).agg(
            y=("y_true", "first"), any_alert=("alert", "any"))
        fp_any = int(((any_fp["y"] == 0) & any_fp["any_alert"]).sum())
        uy_all = unit_years(d)
        fa_any = fp_any / uy_all if uy_all else np.nan
    return {
        "n_onsets": int(len(lt)),
        "detection_rate": float((lt["lead"] > 0).mean()) if len(lt) else np.nan,
        "mean_lead": float(lt["lead"].mean()) if len(lt) else np.nan,
        "false_alarms_per_unit_year": fp / uy if uy else np.nan,
        "false_alarms_any_horizon_per_unit_year": fa_any,
    }


def choose_taus(val_preds: pd.DataFrame) -> dict[int, float]:
    return {int(h): choose_threshold_f1(g["y_true"], g["p"]) for h, g in val_preds.groupby("horizon")}


def cost_curve(val: pd.DataFrame, test: pd.DataFrame, ratios, horizon: int = 1) -> pd.DataFrame:
    """Với mỗi tỷ lệ: chọn τ trên val, áp lên test; trả cost / unit-năm và FN, FP."""
    v, t = val[val["horizon"] == horizon], test[test["horizon"] == horizon]
    uy = max(unit_years(t), 1)
    rows = []
    for r in ratios:
        tau = choose_threshold_cost(v["y_true"], v["p"], r)
        _, fp, fn, _ = confusion(t["y_true"], t["p"], tau)
        rows.append({"ratio": r, "tau": tau, "fn": fn, "fp": fp, "cost_per_unit_year": (r * fn + fp) / uy})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- bootstrap theo khối (unit, năm)
def _blocks(df: pd.DataFrame) -> pd.Series:
    return df["unit_id"].astype(str) + "#" + pd.to_datetime(df["target_month"]).dt.year.astype(str)


def block_bootstrap(df: pd.DataFrame, fn: Callable[[pd.DataFrame], float], n: int = 1000,
                    ci: float = 0.95, seed: int = 0) -> tuple[float, float, float]:
    """Trả (ước lượng điểm, cận dưới, cận trên)."""
    est = fn(df)
    b = _blocks(df)
    keys = b.unique()
    groups = {k: idx for k, idx in df.groupby(b).indices.items()}
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        pick = rng.choice(keys, size=len(keys), replace=True)
        idx = np.concatenate([groups[k] for k in pick])
        v = fn(df.iloc[idx])
        if not np.isnan(v):
            vals.append(v)
    if not vals:
        return est, np.nan, np.nan
    a = (1 - ci) / 2
    return est, float(np.quantile(vals, a)), float(np.quantile(vals, 1 - a))


def paired_bootstrap(a: pd.DataFrame, b: pd.DataFrame, fn: Callable[[np.ndarray, np.ndarray], float],
                     n: int = 1000, seed: int = 0) -> dict:
    """So sánh 2 mô hình trên cùng dòng. diff = fn(a) - fn(b); p_value = P(diff <= 0)."""
    keys = ["unit_id", "origin", "horizon"]
    m = a[keys + ["target_month", "y_true", "p"]].merge(b[keys + ["p"]], on=keys, suffixes=("_a", "_b"))
    blk = _blocks(m)
    ukeys = blk.unique()
    groups = m.groupby(blk).indices
    diff = fn(m["y_true"], m["p_a"]) - fn(m["y_true"], m["p_b"])
    rng = np.random.default_rng(seed)
    ds = []
    for _ in range(n):
        idx = np.concatenate([groups[k] for k in rng.choice(ukeys, size=len(ukeys), replace=True)])
        s = m.iloc[idx]
        v = fn(s["y_true"], s["p_a"]) - fn(s["y_true"], s["p_b"])
        if not np.isnan(v):
            ds.append(v)
    ds = np.asarray(ds)
    return {"diff": float(diff), "lo": float(np.quantile(ds, 0.025)) if len(ds) else np.nan,
            "hi": float(np.quantile(ds, 0.975)) if len(ds) else np.nan,
            "p_value": float((ds <= 0).mean()) if len(ds) else np.nan}


def summarize(preds: pd.DataFrame) -> dict:
    """PR-AUC/ROC-AUC/Brier theo từng tầm."""
    out = {}
    for h, g in preds.groupby("horizon"):
        out[int(h)] = {"pr_auc": pr_auc(g["y_true"], g["p"]), "roc_auc": roc_auc(g["y_true"], g["p"]),
                       "brier": brier(g["y_true"], g["p"]), "n": len(g), "pos": int(g["y_true"].sum())}
    return out
