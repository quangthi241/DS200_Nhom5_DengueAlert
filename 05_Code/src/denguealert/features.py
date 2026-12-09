"""Feature store — bản tham chiếu pandas của spec §4.3–4.4.

Một dòng = (unit, gốc dự báo t, tầm h). Tại gốc t:
  * ca bệnh chỉ biết đến tháng t - delay  -> z_lag{d}, z_lag{d+1}, z_lag{d+2}, z_lag12,
    exceed_lag{d}, z_minus_thr_lag{d}
  * khí hậu biết đến hết tháng t          -> {var}_lag{0..3}, {var}_anom_lag{0..3}
  * thông tin của tháng đích chỉ dùng lịch sử các năm trước -> thr_target, z_clim_target
Nhãn: y = exceed[t+h], onset_target = onset[t+h].

Spark (``jobs/build_features.py``) gọi lại ``build_unit_features`` qua ``applyInPandas`` theo
unit, nên kết quả hai đường giống hệt nhau. Kiểm thử bắt buộc: ``tests/test_no_leakage.py``.

CLI:  python -m denguealert.features --labels labels.parquet --climate unit_climate_monthly.parquet \
          --delay 1 --out features
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .climate import CLIMATE_VARS
from .config import load_config, path

META_COLS = ["unit_id", "country", "origin", "horizon", "target_month", "y", "onset_target"]
QUALITY_COLS = ["n_stations", "climate_coverage"]


def climate_climatology(clim: pd.DataFrame, years: tuple[int, int]) -> pd.DataFrame:
    """Trung bình theo (unit, tháng lịch) trên các năm ``years`` (năm train) -> dùng tính dị thường."""
    c = clim[(clim["month"].dt.year >= years[0]) & (clim["month"].dt.year <= years[1])]
    vars_ = [v for v in CLIMATE_VARS if v in c]
    return (c.assign(cal_month=c["month"].dt.month)
             .groupby(["unit_id", "cal_month"])[vars_].mean()
             .add_suffix("_clim").reset_index())


def build_unit_features(g: pd.DataFrame, delay: int, horizons: list[int], climate_lags: list[int],
                        climate_vars: list[str]) -> pd.DataFrame:
    """g: một đơn vị, lưới tháng liên tục, đã ghép nhãn + khí hậu (+ cột *_clim, lat)."""
    g = g.sort_values("month").reset_index(drop=True)
    d = delay
    base = pd.DataFrame({"unit_id": g["unit_id"], "country": g["country"], "origin": g["month"]})
    for i in range(3):
        base[f"z_lag{d + i}"] = g["z"].shift(d + i)
    base["z_lag12"] = g["z"].shift(max(12, d))
    base[f"exceed_lag{d}"] = g["exceed"].shift(d)
    base[f"z_minus_thr_lag{d}"] = (g["z"] - g["thr"]).shift(d)
    for v in climate_vars:
        anom = g[v] - g[v + "_clim"] if v + "_clim" in g else None
        for L in climate_lags:
            base[f"{v}_lag{L}"] = g[v].shift(L)
            if anom is not None:
                base[f"{v}_anom_lag{L}"] = anom.shift(L)
    for q in QUALITY_COLS:
        base[q] = g[q] if q in g else np.nan
    mo = g["month"].dt.month
    base["month_sin"] = np.sin(2 * np.pi * mo / 12)
    base["month_cos"] = np.cos(2 * np.pi * mo / 12)
    lat = g["lat"] if "lat" in g else pd.Series(np.nan, index=g.index)
    base["abs_lat"] = lat.abs()
    base["hemisphere"] = np.sign(lat)

    out = []
    for h in horizons:
        f = base.copy()
        f["horizon"] = h
        f["target_month"] = g["month"].shift(-h)
        f["y"] = g["exceed"].shift(-h)
        f["onset_target"] = g["onset"].shift(-h)
        f["thr_target"] = g["thr"].shift(-h)            # chỉ từ các năm trước tháng đích
        f["z_clim_target"] = g["clim_mean"].shift(-h)
        tm = f["target_month"].dt.month
        f["target_month_sin"] = np.sin(2 * np.pi * tm / 12)
        f["target_month_cos"] = np.cos(2 * np.pi * tm / 12)
        out.append(f)
    return pd.concat(out, ignore_index=True)


def build_features(labels: pd.DataFrame, climate: pd.DataFrame | None, delay: int,
                   horizons: list[int], climate_lags: list[int], clim_years: tuple[int, int],
                   units: pd.DataFrame | None = None, drop_unlabelled: bool = True,
                   use_climate: bool = True) -> pd.DataFrame:
    df = labels.copy()
    vars_: list[str] = []
    if use_climate and climate is not None and not climate.empty:
        vars_ = [v for v in CLIMATE_VARS if v in climate and climate[v].notna().any()]
        keep = ["unit_id", "month"] + vars_ + [q for q in QUALITY_COLS if q in climate]
        df = df.merge(climate[keep], on=["unit_id", "month"], how="left")
        cc = climate_climatology(climate, clim_years)
        df = df.merge(cc, on=["unit_id", "cal_month"], how="left")
    if units is not None and "lat" in units:
        df = df.merge(units[["unit_id", "lat"]], on="unit_id", how="left")
    parts = [build_unit_features(g, delay, horizons, climate_lags, vars_)
             for _, g in df.groupby("unit_id", sort=False)]
    f = pd.concat(parts, ignore_index=True)
    if drop_unlabelled:
        f = f[f["y"].notna()].reset_index(drop=True)
    return f


def feature_columns(df: pd.DataFrame) -> list[str]:
    """Cột đặc trưng = mọi cột số trừ meta/nhãn."""
    skip = set(META_COLS) | {"split", "year"}
    return [c for c in df.columns if c not in skip and pd.api.types.is_numeric_dtype(df[c])]


def from_cfg(cfg: dict, labels: pd.DataFrame, climate: pd.DataFrame | None,
             units: pd.DataFrame | None = None, **kw) -> pd.DataFrame:
    fc = cfg["forecast"]
    return build_features(labels, climate, kw.pop("delay", fc["delay"]), fc["horizons"],
                          fc["climate_lags"], tuple(cfg["splits"]["target"]["train"]),
                          units=units, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--labels", default="labels.parquet")
    ap.add_argument("--climate", default="unit_climate_monthly.parquet",
                    help="file trong processed/; 'none' = không dùng khí hậu")
    ap.add_argument("--delay", type=int)
    ap.add_argument("--out", default="features.parquet")
    a = ap.parse_args()
    cfg = load_config(a.config)
    lab = pd.read_parquet(path(cfg, "processed", a.labels))
    clim = None if a.climate == "none" else pd.read_parquet(path(cfg, "processed", a.climate))
    up = path(cfg, "processed", "units.parquet")
    units = pd.read_parquet(up) if up.exists() else None
    kw = {} if a.delay is None else {"delay": a.delay}
    f = from_cfg(cfg, lab, clim, units, **kw)
    out = path(cfg, "processed", a.out, mkdir=True)
    f.to_parquet(out, index=False)
    print(f"[features] {len(f)} dòng, {len(feature_columns(f))} đặc trưng -> {out}")


if __name__ == "__main__":
    main()
