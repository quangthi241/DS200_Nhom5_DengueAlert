"""Khí hậu tháng theo đơn vị (spec §4.5) — bản tham chiếu pandas.

Spark tương đương: ``jobs/climate_monthly.py`` (cùng công thức). Ghi chú thực thi: IDW được
áp trên **giá trị tháng của từng trạm** (trạm phải phủ >= 50% số ngày trong tháng), chọn k trạm
gần nhất có số liệu trong tháng — đúng ý "k trạm gần nhất có số liệu trong tháng" của spec.

Biến tháng: tmean, tmax, tmin, prcp_sum, rain_days, max_dry_spell, rh_mean (chỉ POWER).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CLIMATE_VARS = ["tmean", "tmax", "tmin", "prcp_sum", "rain_days", "max_dry_spell", "rh_mean"]
MIN_STATION_COVERAGE = 0.5


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def longest_run(mask: np.ndarray) -> int:
    best = cur = 0
    for v in mask:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def monthly_from_daily(daily: pd.DataFrame, id_col: str, rain_day_mm: float = 1.0,
                       rh_col: str | None = None) -> pd.DataFrame:
    """daily: [id_col, date, tmax, tmin, tavg?, prcp, (rh?)] (đơn vị °C, mm).

    tmean = tavg nếu có, ngược lại (tmax+tmin)/2. Ngày khô = prcp < rain_day_mm.
    max_dry_spell = chuỗi ngày khô dài nhất trong tháng (chỉ trên các ngày có prcp).
    coverage = số ngày có ít nhất 1 biến / số ngày của tháng.
    """
    d = daily.copy()
    d["date"] = pd.to_datetime(d["date"])
    if "tavg" not in d:
        d["tavg"] = np.nan
    d["tmean_d"] = d["tavg"].fillna((d["tmax"] + d["tmin"]) / 2)
    d["month"] = d["date"].dt.to_period("M").dt.to_timestamp()
    d = d.sort_values([id_col, "date"])

    def agg(g: pd.DataFrame) -> pd.Series:
        p = g["prcp"].dropna()
        has = g[["tmax", "tmin", "tmean_d", "prcp"]].notna().any(axis=1).sum()
        days = pd.Timestamp(g.name[1]).days_in_month   # g.name = (id, month)
        r = {
            "tmean": g["tmean_d"].mean(), "tmax": g["tmax"].mean(), "tmin": g["tmin"].mean(),
            "prcp_sum": p.sum() if len(p) else np.nan,
            "rain_days": float((p >= rain_day_mm).sum()) if len(p) else np.nan,
            "max_dry_spell": float(longest_run((p < rain_day_mm).to_numpy())) if len(p) else np.nan,
            "coverage": has / days,
        }
        if rh_col:
            r["rh_mean"] = g[rh_col].mean()
        return pd.Series(r)

    return d.groupby([id_col, "month"]).apply(agg).reset_index()


def unit_station_map(units: pd.DataFrame, stations: pd.DataFrame, radius_km: float = 150,
                     max_candidates: int = 10) -> pd.DataFrame:
    """units[unit_id, lat, lon] × stations[station_id, lat, lon] -> các trạm trong bán kính, xếp theo khoảng cách."""
    rows = []
    st_lat, st_lon = stations["lat"].to_numpy(), stations["lon"].to_numpy()
    for u in units.itertuples(index=False):
        if pd.isna(u.lat):
            continue
        dist = haversine_km(u.lat, u.lon, st_lat, st_lon)
        idx = np.where(dist <= radius_km)[0]
        idx = idx[np.argsort(dist[idx])][:max_candidates]
        for r, i in enumerate(idx):
            rows.append((u.unit_id, stations["station_id"].iat[i], float(dist[i]), r))
    return pd.DataFrame(rows, columns=["unit_id", "station_id", "dist_km", "rank"])


def idw_unit_monthly(station_monthly: pd.DataFrame, smap: pd.DataFrame, k: int = 3) -> pd.DataFrame:
    """Gộp IDW (w = 1/max(d, 1 km)^2) k trạm gần nhất có coverage >= 0,5 trong tháng."""
    sm = station_monthly[station_monthly["coverage"] >= MIN_STATION_COVERAGE]
    j = smap.merge(sm, on="station_id")
    j = j.sort_values(["unit_id", "month", "dist_km"])
    j = j.groupby(["unit_id", "month"]).head(k).copy()
    j["w"] = 1.0 / j["dist_km"].clip(lower=1.0) ** 2      # spec §12: 1/max(d,1 km)^2
    vars_ = [v for v in CLIMATE_VARS if v in j and v != "rh_mean"]

    def comb(g: pd.DataFrame) -> pd.Series:
        out = {}
        for v in vars_:
            m = g[v].notna()
            out[v] = np.average(g.loc[m, v], weights=g.loc[m, "w"]) if m.any() else np.nan
        out["n_stations"] = float(len(g))
        out["climate_coverage"] = float(g["coverage"].mean())
        return pd.Series(out)

    res = j.groupby(["unit_id", "month"]).apply(comb).reset_index()
    res["climate_source"] = "ghcn"
    return res


def combine_sources(ghcn: pd.DataFrame | None, power: pd.DataFrame | None, mode: str) -> pd.DataFrame:
    """mode: 'ghcn' | 'power' | 'both' (GHCN chính, thiếu thì lấy POWER; rh_mean luôn từ POWER)."""
    if mode == "ghcn":
        out = ghcn.copy()
    elif mode == "power":
        out = power.copy()
    elif mode == "both":
        if ghcn is None or ghcn.empty:
            return power.copy()
        if power is None or power.empty:
            return ghcn.copy()
        out = ghcn.merge(power, on=["unit_id", "month"], how="outer", suffixes=("", "_pw"))
        for v in CLIMATE_VARS:
            if v + "_pw" in out:
                out[v] = out[v].fillna(out[v + "_pw"]) if v in out else out[v + "_pw"]
        for q in ("climate_coverage", "n_stations"):
            if q + "_pw" in out:
                out[q] = out[q].fillna(out[q + "_pw"]) if q in out else out[q + "_pw"]
        src_missing = out["climate_source"].isna()
        out["climate_source"] = np.where(src_missing, "power", "ghcn+power")
        out = out[[c for c in out.columns if not c.endswith("_pw")]]
    else:
        raise ValueError(mode)
    for v in CLIMATE_VARS:
        if v not in out:
            out[v] = np.nan
    return out


def power_monthly(power_daily: pd.DataFrame, rain_day_mm: float = 1.0) -> pd.DataFrame:
    """power_daily[unit_id, date, T2M, T2M_MAX, T2M_MIN, RH2M, PRECTOTCORR] -> tháng."""
    d = power_daily.rename(columns={"T2M": "tavg", "T2M_MAX": "tmax", "T2M_MIN": "tmin",
                                    "PRECTOTCORR": "prcp", "RH2M": "rh"})
    m = monthly_from_daily(d, "unit_id", rain_day_mm, rh_col="rh")
    m = m.rename(columns={"coverage": "climate_coverage"})
    m["n_stations"] = 0.0
    m["climate_source"] = "power"
    return m
