"""Gộp khí hậu GHCN + POWER thành bảng dùng cho feature store (spec §4.5 bước 3).

  --mode both  : GHCN chính, tháng/biến thiếu lấy từ POWER, rh_mean từ POWER (mặc định)
  --mode ghcn | power : chỉ một nguồn
Đầu ra: processed/unit_climate_monthly.parquet

CLI:  python -m denguealert.jobs.combine_climate [--mode both]
"""
from __future__ import annotations

import argparse

import pandas as pd

from ..climate import combine_sources
from ..config import load_config, path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--mode", choices=["ghcn", "power", "both"], default="both")
    a = ap.parse_args()
    cfg = load_config(a.config)
    rd = lambda n: pd.read_parquet(p) if (p := path(cfg, "processed", n)).exists() else None
    out = combine_sources(rd("unit_climate_monthly_ghcn.parquet"), rd("unit_climate_monthly_power.parquet"), a.mode)
    out["month"] = pd.to_datetime(out["month"])
    dest = path(cfg, "processed", "unit_climate_monthly.parquet")
    out.to_parquet(dest, index=False)
    print(f"[combine_climate] {a.mode}: {len(out)} unit-tháng, {out['unit_id'].nunique()} đơn vị -> {dest}")


if __name__ == "__main__":
    main()
