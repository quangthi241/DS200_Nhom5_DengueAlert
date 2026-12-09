"""D1 — tải OpenDengue V1.3.1 (Temporal extract) và giải nén.

CLI:  python -m denguealert.ingest.download_opendengue
"""
from __future__ import annotations

import argparse
import zipfile

from ..config import load_config, path
from .http import download


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg = load_config(a.config)
    url = cfg["sources"]["opendengue_url"]
    z = download(url, path(cfg, "raw", "opendengue", url.rsplit("/", 1)[1], mkdir=True))
    csv = path(cfg, "raw", "opendengue", cfg["sources"]["opendengue_csv"])
    if not csv.exists():
        with zipfile.ZipFile(z) as zf:
            names = [n for n in zf.namelist() if n.endswith(".csv") and not n.startswith("__MACOSX")]
            zf.extract(names[0], csv.parent)
            (csv.parent / names[0]).rename(csv)
    print(f"[opendengue] {csv} ({csv.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
