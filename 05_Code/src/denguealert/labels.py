"""Ngưỡng dịch (endemic channel), vượt ngưỡng và khởi phát — đúng spec §4.2.

    z = log1p(cases)
    thr[u,y,m] = mean(z[u,y-K..y-1,m]) + k_sigma * sd(z[u,y-K..y-1,m])   (sd mẫu, ddof=1)
    cần >= min_history năm có số liệu, ngược lại thr = NaN (không gán nhãn)
    exceed = (z > thr) & (cases >= min_cases);  NaN khi thr hoặc cases thiếu
    onset  = exceed[t] == 1 & exceed[t-1] == 0   (tháng trước phải biết và = 0)

Biến thể cho E4: method="quantile" dùng phân vị ``q`` (mặc định 0,75) của K năm trước.

CLI:  python -m denguealert.labels [--k-sigma 2.0] [--method meansd|quantile] [--out labels.parquet]
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .config import load_config, path

LABEL_COLS = ["z", "clim_mean", "thr", "exceed", "onset"]


def _unit_labels(g: pd.DataFrame, K: int, k_sigma: float, min_history: int, min_cases: float,
                 method: str, q: float) -> pd.DataFrame:
    g = g.sort_values("month").copy()
    g["z"] = np.log1p(g["cases"].astype(float))
    years = np.arange(g["year"].min(), g["year"].max() + 1)
    piv = g.pivot_table(index="year", columns="cal_month", values="z", aggfunc="first")
    piv = piv.reindex(index=years, columns=range(1, 13))
    hist = piv.shift(1)                                  # chỉ dùng các năm TRƯỚC
    roll = hist.rolling(window=K, min_periods=min_history)
    mean = roll.mean()
    if method == "meansd":
        thr = mean + k_sigma * roll.std(ddof=1)
    elif method == "quantile":
        thr = roll.quantile(q)
    else:
        raise ValueError(f"method không hợp lệ: {method}")
    yi = (g["year"].to_numpy() - years[0]).astype(int)
    mi = g["cal_month"].to_numpy().astype(int) - 1
    g["clim_mean"] = mean.to_numpy()[yi, mi]
    g["thr"] = thr.to_numpy()[yi, mi]

    known = g["thr"].notna() & g["cases"].notna()
    exc = (g["z"] > g["thr"]) & (g["cases"] >= min_cases)
    g["exceed"] = np.where(known, exc.astype(float), np.nan)
    prev = g["exceed"].shift(1)
    # yêu cầu tháng trước liền kề (lưới đã liên tục sau complete_grid)
    contiguous = g["month"].shift(1) == g["month"] - pd.offsets.MonthBegin(1)
    g["onset"] = np.where(g["exceed"].notna() & prev.notna() & contiguous,
                          ((g["exceed"] == 1) & (prev == 0)).astype(float), np.nan)
    return g


def compute_labels(m: pd.DataFrame, K: int = 5, k_sigma: float = 2.0, min_history: int = 3,
                   min_cases: float = 10, method: str = "meansd", q: float = 0.75) -> pd.DataFrame:
    """m: bảng tháng (unit_id, month, year, cal_month, cases, ...) trên lưới liên tục."""
    parts = [_unit_labels(g, K, k_sigma, min_history, min_cases, method, q)
             for _, g in m.groupby("unit_id", sort=False)]
    if not parts:
        return m.assign(**{c: np.nan for c in LABEL_COLS})
    return pd.concat(parts, ignore_index=True)


def labels_from_cfg(m: pd.DataFrame, cfg: dict, **override) -> pd.DataFrame:
    p = dict(cfg["labels"])
    p.update(override)
    return compute_labels(m, K=p["K"], k_sigma=p["k_sigma"], min_history=p["min_history"],
                          min_cases=p["min_cases"], method=p.get("method", "meansd"),
                          q=p.get("q", 0.75))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--k-sigma", type=float)
    ap.add_argument("--method", choices=["meansd", "quantile"], default="meansd")
    ap.add_argument("--out", default="labels.parquet")
    a = ap.parse_args()
    cfg = load_config(a.config)
    m = pd.read_parquet(path(cfg, "processed", "dengue_monthly.parquet"))
    ov = {"method": a.method}
    if a.k_sigma is not None:
        ov["k_sigma"] = a.k_sigma
    lab = labels_from_cfg(m, cfg, **ov)
    out = path(cfg, "processed", a.out, mkdir=True)
    lab.to_parquet(out, index=False)
    print(f"[labels] {int(lab['exceed'].notna().sum())} unit-tháng có nhãn, "
          f"{int(lab['onset'].eq(1).sum())} onset -> {out}")


if __name__ == "__main__":
    main()
