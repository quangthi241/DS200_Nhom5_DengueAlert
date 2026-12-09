"""D4 — NASA POWER daily point API cho tâm các đơn vị của nước đích (có độ ẩm RH2M).

Cache 1 file JSON / đơn vị trong raw/power/; nghỉ giữa các request (mặc định 1 s) để lịch sự.
Đầu ra: processed/power_daily.parquet và processed/unit_climate_monthly_power.parquet

CLI:  python -m denguealert.ingest.download_power [--countries VNM KHM LAO PHL MYS] [--sleep 1.0]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time

import pandas as pd
import requests

from ..climate import power_monthly
from ..config import load_config, path
from .http import UA


def fetch(cfg: dict, lat: float, lon: float, cache, sleep: float) -> dict:
    if cache.exists():
        return json.loads(cache.read_text())
    s = cfg["sources"]
    params = {"parameters": ",".join(s["power_parameters"]), "community": "AG", "latitude": round(lat, 4),
              "longitude": round(lon, 4), "start": s["power_start"], "end": s["power_end"], "format": "JSON"}
    for attempt in range(5):
        r = requests.get(s["power_url"], params=params, headers=UA, timeout=180)
        if r.status_code == 200:
            cache.write_text(r.text)
            time.sleep(sleep)
            return r.json()
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"POWER lỗi {r.status_code} tại ({lat},{lon})")


def to_daily(js: dict, unit_id: str) -> pd.DataFrame:
    par = js["properties"]["parameter"]
    df = pd.DataFrame(par)
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df = df.replace(-999.0, float("nan"))
    df.index.name = "date"
    return df.reset_index().assign(unit_id=unit_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--countries", nargs="+")
    ap.add_argument("--sleep", type=float, default=1.0)
    a = ap.parse_args()
    cfg = load_config(a.config)
    c = cfg["countries"]
    countries = a.countries or (c["target_main"] + c["target_aux"])
    units = pd.read_parquet(path(cfg, "processed", "units.parquet"))
    units = units[units["country"].isin(countries) & units["lat"].notna()]
    cdir = path(cfg, "raw", "power", mkdir=True)
    cdir.mkdir(parents=True, exist_ok=True)
    parts = []
    for i, u in enumerate(units.itertuples(index=False), 1):
        key = hashlib.md5(u.unit_id.encode()).hexdigest()[:12]
        js = fetch(cfg, u.lat, u.lon, cdir / f"{key}.json", a.sleep)
        parts.append(to_daily(js, u.unit_id))
        if i % 20 == 0:
            print(f"  POWER {i}/{len(units)}")
    daily = pd.concat(parts, ignore_index=True)
    daily.to_parquet(path(cfg, "processed", "power_daily.parquet"), index=False)
    m = power_monthly(daily, cfg["climate"]["rain_day_mm"])
    out = path(cfg, "processed", "unit_climate_monthly_power.parquet")
    m.to_parquet(out, index=False)
    print(f"[power] {units.shape[0]} đơn vị, {len(m)} unit-tháng -> {out}")


if __name__ == "__main__":
    main()
