"""D2/D3 — tải NOAA GHCN-Daily theo năm (csv/by_year/YYYY.csv) + stations/inventory.

Mỗi năm ~1,3 GB; 1993–2024 ≈ 40 GB. Có resume và kiểm tra kích thước.
Thay thế nhanh hơn (cần AWS CLI):  aws s3 sync --no-sign-request s3://noaa-ghcn-pds/csv/by_year/ <dir>

CLI:  python -m denguealert.ingest.download_ghcn --years 1993 2024 [--meta-only]
"""
from __future__ import annotations

import argparse

from ..config import load_config, path
from .http import download


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--years", nargs=2, type=int)
    ap.add_argument("--meta-only", action="store_true")
    a = ap.parse_args()
    cfg = load_config(a.config)
    base = cfg["sources"]["ghcn_base_url"]
    for name in ("ghcnd-stations.txt", "ghcnd-inventory.txt"):
        download(f"{base}/{name}", path(cfg, "raw", "ghcn", name, mkdir=True))
    if a.meta_only:
        return
    y0, y1 = a.years or cfg["sources"]["ghcn_years"]
    for y in range(y0, y1 + 1):
        download(f"{base}/csv/by_year/{y}.csv", path(cfg, "raw", "ghcn", "by_year", f"{y}.csv", mkdir=True))


if __name__ == "__main__":
    main()
