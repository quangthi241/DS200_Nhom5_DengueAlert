"""D5 — tải ranh giới geoBoundaries (gbOpen) dạng GeoJSON đơn giản hoá cho từng nước/cấp.

CLI:  python -m denguealert.ingest.download_boundaries --iso VNM KHM LAO PHL MYS THA TWN --level ADM1
      python -m denguealert.ingest.download_boundaries --iso BRA COL PER PHL --level ADM2
"""
from __future__ import annotations

import argparse

import requests

from ..config import load_config, path
from .http import UA, download


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--iso", nargs="+", required=True)
    ap.add_argument("--level", choices=["ADM1", "ADM2"], required=True)
    a = ap.parse_args()
    cfg = load_config(a.config)
    api = cfg["sources"]["geoboundaries_api"]
    for iso in a.iso:
        meta = requests.get(f"{api}/{iso}/{a.level}/", headers=UA, timeout=60).json()
        url = meta.get("simplifiedGeometryGeoJSON") or meta["gjDownloadURL"]
        download(url, path(cfg, "raw", "boundaries", f"{iso}_{a.level}.geojson", mkdir=True))
        print(f"[boundaries] {iso} {a.level}: {meta.get('admUnitCount')} đơn vị, giấy phép {meta.get('boundaryLicense')}")


if __name__ == "__main__":
    main()
