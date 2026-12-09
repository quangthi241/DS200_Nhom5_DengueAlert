"""Đọc ghcnd-stations.txt (định dạng cột cố định) -> DataFrame [station_id, lat, lon, elev, name, fips]."""
from __future__ import annotations

import pandas as pd

COLSPECS = [(0, 11), (12, 20), (21, 30), (31, 37), (41, 71)]
NAMES = ["station_id", "lat", "lon", "elev", "name"]


def read_stations(path) -> pd.DataFrame:
    s = pd.read_fwf(path, colspecs=COLSPECS, names=NAMES, dtype={"station_id": str})
    s["fips"] = s["station_id"].str[:2]
    return s
