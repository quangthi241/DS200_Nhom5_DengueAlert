"""Chuẩn hoá OpenDengue về chuỗi tháng theo đơn vị (spec §4.1) — bản tham chiếu pandas.

Bản Spark tương đương: ``denguealert.jobs.dengue_normalize`` (gọi lại ``normalize_frame``
qua ``applyInPandas`` cho bước gộp, nên logic giống hệt).

CLI:
    python -m denguealert.normalize --countries VNM KHM LAO PHL MYS THA BRA COL MEX PER TWN
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .config import load_config, path

USECOLS = ["adm_0_name", "adm_1_name", "adm_2_name", "full_name", "ISO_A0",
           "calendar_start_date", "calendar_end_date", "Year", "dengue_total",
           "S_res", "T_res", "UUID"]
OUT_COLS = ["unit_id", "country", "adm_name", "s_res", "month", "year", "cal_month", "cases"]
MIN_WEEKS_PER_MONTH = 4


def read_opendengue(csv_path, countries: list[str] | None = None,
                    s_res=("Admin1", "Admin2"), t_res=("Week", "Month")) -> pd.DataFrame:
    df = pd.read_csv(csv_path, usecols=USECOLS, low_memory=False, na_values=["NA"])
    keep = df["S_res"].isin(s_res) & df["T_res"].isin(t_res)
    if countries:
        keep &= df["ISO_A0"].isin(countries)
    return df.loc[keep].reset_index(drop=True)


def normalize_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Bản ghi thô (tuần/tháng) -> 1 dòng / (unit, tháng). Không lọc đơn vị, không lấp lưới.

    Quy tắc:
      * tháng của bản ghi tuần = tháng chứa (start + 3 ngày); bản ghi tháng = tháng chứa ngày giữa kỳ;
      * trùng cùng tuần/tháng từ nhiều nguồn -> lấy max;
      * tuần gộp thành tháng (tổng), chỉ hợp lệ khi có >= 4 tuần;
      * ưu tiên chuỗi tuần (mịn hơn) rồi đến bản ghi tháng.
    """
    if df.empty:
        return pd.DataFrame(columns=OUT_COLS)
    d = df.copy()
    start = pd.to_datetime(d["calendar_start_date"])
    end = pd.to_datetime(d["calendar_end_date"])
    # spec §12: tuần gán theo ngày giữa tuần (start + 3 ngày); bản ghi tháng theo giữa kỳ
    d["mid"] = np.where(d["T_res"] == "Week", start + pd.Timedelta(days=3), start + (end - start) / 2)
    d["mid"] = pd.to_datetime(d["mid"])
    d["month"] = d["mid"].dt.to_period("M").dt.to_timestamp()
    d["unit_id"] = d["ISO_A0"] + "|" + d["full_name"]
    d["adm_name"] = np.where(d["S_res"] == "Admin2", d["adm_2_name"], d["adm_1_name"])
    d["cases"] = pd.to_numeric(d["dengue_total"], errors="coerce")
    d = d.dropna(subset=["cases"])
    meta = d.groupby("unit_id").agg(country=("ISO_A0", "first"), adm_name=("adm_name", "first"),
                                    s_res=("S_res", "first"))

    wk = d[d["T_res"] == "Week"]
    wk = wk.groupby(["unit_id", "calendar_start_date"], as_index=False).agg(
        cases=("cases", "max"), month=("month", "first"))
    wk = wk.groupby(["unit_id", "month"], as_index=False).agg(
        cases=("cases", "sum"), n_weeks=("cases", "size"))
    wk = wk[wk["n_weeks"] >= MIN_WEEKS_PER_MONTH].assign(prio=0)[["unit_id", "month", "cases", "prio"]]

    mo = d[d["T_res"] == "Month"].groupby(["unit_id", "month"], as_index=False)["cases"].max()
    mo = mo.assign(prio=1)

    both = pd.concat([wk, mo], ignore_index=True).sort_values(["unit_id", "month", "prio"])
    out = both.drop_duplicates(["unit_id", "month"], keep="first").drop(columns="prio")
    out = out.join(meta, on="unit_id")
    out["year"] = out["month"].dt.year
    out["cal_month"] = out["month"].dt.month
    return out[OUT_COLS].reset_index(drop=True)


def complete_grid(m: pd.DataFrame) -> pd.DataFrame:
    """Lấp lưới tháng liên tục giữa tháng đầu và cuối của mỗi đơn vị; tháng thiếu -> cases=NaN."""
    parts = []
    for uid, g in m.groupby("unit_id", sort=False):
        idx = pd.date_range(g["month"].min(), g["month"].max(), freq="MS")
        gg = g.set_index("month").reindex(idx)
        gg.index.name = "month"
        for c in ("unit_id", "country", "adm_name", "s_res"):
            gg[c] = g[c].iloc[0]
        parts.append(gg.reset_index())
    if not parts:
        return m
    out = pd.concat(parts, ignore_index=True)
    out["year"] = out["month"].dt.year
    out["cal_month"] = out["month"].dt.month
    return out[OUT_COLS]


def filter_units(m: pd.DataFrame, source_countries: set[str], min_mean_cases: float,
                 min_months: int, max_units: int) -> pd.DataFrame:
    """Lọc đơn vị cho các nước NGUỒN (spec §4.1). Nước đích giữ nguyên toàn bộ đơn vị."""
    st = m.groupby("unit_id").agg(country=("country", "first"), mean_cases=("cases", "mean"),
                                  n=("cases", "count"), total=("cases", "sum"))
    ok_src = (st["mean_cases"] >= min_mean_cases) & (st["n"] >= min_months)
    st = st[~st["country"].isin(source_countries) | ok_src]
    st = st.sort_values("total", ascending=False)
    st["rank"] = st.groupby("country").cumcount()
    st = st[~st["country"].isin(source_countries) | (st["rank"] < max_units)]
    return m[m["unit_id"].isin(st.index)].reset_index(drop=True)


def run(cfg: dict, countries: list[str]) -> pd.DataFrame:
    raw = path(cfg, "raw", "opendengue", cfg["sources"]["opendengue_csv"])
    m = normalize_frame(read_opendengue(raw, countries))
    m = complete_grid(m)
    groups = cfg["countries"]["source_groups"]
    sources = set().union(*groups.values()) - set(cfg["countries"]["target_main"]) - set(cfg["countries"]["target_aux"])
    u = cfg["units"]
    m = filter_units(m, sources, u["min_mean_cases"], u["min_months"], u["max_units_per_country"])
    out = path(cfg, "processed", "dengue_monthly.parquet", mkdir=True)
    m.to_parquet(out, index=False)
    print(f"[normalize] {m['unit_id'].nunique()} đơn vị, {len(m)} unit-tháng -> {out}")
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--countries", nargs="+")
    a = ap.parse_args()
    cfg = load_config(a.config)
    c = cfg["countries"]
    default = c["target_main"] + c["target_aux"] + sorted(set().union(*c["source_groups"].values()))
    run(cfg, a.countries or default)


if __name__ == "__main__":
    main()
