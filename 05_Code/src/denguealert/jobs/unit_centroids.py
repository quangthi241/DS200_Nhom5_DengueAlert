"""Tâm đơn vị hành chính từ geoBoundaries + ghép tên OpenDengue (spec §4.5 bước 1).

Chạy trên driver (pandas): số đơn vị nhỏ (vài nghìn), không cần Spark.
Ghép tên: chuẩn hoá (bỏ dấu, viết hoa, bỏ tiền tố hành chính) -> khớp chính xác -> rapidfuzz
token_sort_ratio >= 90 -> file sửa tay configs/name_crosswalk.csv (ưu tiên cao nhất).
Đầu ra: processed/units.parquet (unit_id, country, adm_name, lat, lon, match_name, match_score)
        outputs/e0/name_matching.csv (để kiểm tra bằng mắt)

CLI:  python -m denguealert.jobs.unit_centroids
"""
from __future__ import annotations

import argparse
import json
import re

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process
from unidecode import unidecode

from ..config import CODE_ROOT, load_config, path

PREFIXES = r"^(TINH|THANH PHO|TP\.?|PROVINCE OF|PROVINCE|CHANGWAT|KHETT|KHAETH|MUNICIPIO DE|DEPARTAMENTO DE|CITY OF)\s+"
THRESHOLD = 90                      # spec §12


def norm(s: str) -> str:
    s = unidecode(str(s)).upper().replace("-", " ").replace("–", " ")
    s = re.sub(PREFIXES, "", s)
    s = re.sub(r"\b(PROVINCE|CITY|MUNICIPALITY)\b", "", s)
    return re.sub(r"[^A-Z0-9 ]", "", re.sub(r"\s+", " ", s)).strip()


def ring_centroid(ring) -> tuple[float, float, float]:
    """Tâm + diện tích (shoelace) của một vòng [lon, lat]."""
    x, y = np.asarray(ring, float).T[:2]
    a = x[:-1] * y[1:] - x[1:] * y[:-1]
    A = a.sum() / 2
    if abs(A) < 1e-12:
        return float(x.mean()), float(y.mean()), 0.0
    cx = ((x[:-1] + x[1:]) * a).sum() / (6 * A)
    cy = ((y[:-1] + y[1:]) * a).sum() / (6 * A)
    return float(cx), float(cy), abs(A)


def feature_centroid(geom: dict) -> tuple[float, float]:
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    best = max((ring_centroid(p[0]) for p in polys), key=lambda r: r[2])   # đa giác ngoài lớn nhất
    return best[1], best[0]


def boundary_table(cfg, iso: str, level: str) -> pd.DataFrame | None:
    f = path(cfg, "raw", "boundaries", f"{iso}_{level}.geojson")
    if not f.exists():
        return None
    gj = json.loads(f.read_text())
    rows = []
    for ft in gj["features"]:
        name = ft["properties"].get("shapeName")
        lat, lon = feature_centroid(ft["geometry"])
        rows.append({"boundary_name": name, "key": norm(name), "lat": lat, "lon": lon})
    return pd.DataFrame(rows)


def match_units(units: pd.DataFrame, cfg) -> pd.DataFrame:
    cw = pd.read_csv(CODE_ROOT / "configs" / "name_crosswalk.csv")
    out = []
    for (iso, s_res), g in units.groupby(["country", "s_res"]):
        level = "ADM1" if s_res == "Admin1" else "ADM2"
        b = boundary_table(cfg, iso, level)
        for u in g.itertuples(index=False):
            rec = {"unit_id": u.unit_id, "country": iso, "adm_name": u.adm_name, "lat": np.nan, "lon": np.nan,
                   "match_name": None, "match_score": 0.0}
            if b is not None:
                over = cw[(cw["iso"] == iso) & (cw["adm_level"] == level) & (cw["opendengue_name"] == u.adm_name)]
                key = norm(over["boundary_name"].iloc[0]) if len(over) else norm(u.adm_name)
                hit = b[b["key"] == key]
                score = 100.0 if len(hit) else 0.0
                if hit.empty:
                    m = process.extractOne(key, b["key"].tolist(), scorer=fuzz.token_sort_ratio)
                    if m and m[1] >= THRESHOLD:
                        hit, score = b[b["key"] == m[0]], float(m[1])
                if len(hit):
                    h = hit.iloc[0]
                    rec.update(lat=h["lat"], lon=h["lon"], match_name=h["boundary_name"], match_score=score)
            out.append(rec)
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg = load_config(a.config)
    m = pd.read_parquet(path(cfg, "processed", "dengue_monthly.parquet"))
    units = m.groupby("unit_id").agg(country=("country", "first"), adm_name=("adm_name", "first"),
                                     s_res=("s_res", "first")).reset_index()
    res = match_units(units, cfg)
    res.to_parquet(path(cfg, "processed", "units.parquet", mkdir=True), index=False)
    res.to_csv(path(cfg, "outputs", "e0", "name_matching.csv", mkdir=True), index=False)
    rate = res.groupby("country")["lat"].apply(lambda s: f"{s.notna().sum()}/{len(s)}")
    print("[unit_centroids] tỷ lệ ghép tên theo nước:\n" + rate.to_string())


if __name__ == "__main__":
    main()
