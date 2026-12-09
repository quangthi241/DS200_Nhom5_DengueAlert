"""Tiện ích chung cho job Spark: tạo SparkSession, đo thời gian, ghi outputs/sys/*.csv."""
from __future__ import annotations

import argparse
import csv
import re
import time
from contextlib import contextmanager
from datetime import datetime

from ..config import load_config, path

# Mã nước GHCN (FIPS 10-4, 2 ký tự đầu của ID trạm) -> ISO3 cho các nước của đề tài
FIPS_TO_ISO = {"VM": "VNM", "CB": "KHM", "LA": "LAO", "RP": "PHL", "MY": "MYS", "TH": "THA",
               "BR": "BRA", "CO": "COL", "MX": "MEX", "PE": "PER", "TW": "TWN"}
ISO_TO_FIPS = {v: k for k, v in FIPS_TO_ISO.items()}


def base_parser(desc: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=desc)
    ap.add_argument("--config")
    ap.add_argument("--master", help="vd. local[1], local[4], spark://spark-master:7077")
    ap.add_argument("--workers", type=int, help="số worker để ghi log (mặc định đọc từ local[N])")
    ap.add_argument("--tag", default="", help="nhãn cấu hình ghi vào cột config của sys/*.csv")
    return ap


def workers_of(master: str, given: int | None) -> int:
    if given:
        return given
    m = re.match(r"local\[(\d+)\]", master or "")
    return int(m.group(1)) if m else 0


def get_spark(cfg: dict, master: str | None, app: str):
    from pyspark.sql import SparkSession
    sc = cfg["spark"]
    b = (SparkSession.builder.appName(f"denguealert-{app}")
         .master(master or sc["master"])
         .config("spark.driver.memory", sc["driver_memory"])
         .config("spark.sql.shuffle.partitions", sc["shuffle_partitions"])
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.sql.execution.arrow.pyspark.enabled", "true")
         .config("spark.sql.sources.partitionOverwriteMode", "dynamic"))
    return b.getOrCreate()


def log_sys(cfg: dict, file: str, experiment: str, config: str, workers: int, seconds: float, **extra):
    """Ghi 1 dòng vào outputs/sys/<file>.csv (đầu vào của tab_sys / fig_scaling)."""
    out = path(cfg, "outputs", "sys", f"{file}.csv", mkdir=True)
    row = {"experiment": experiment, "config": config, "workers": workers, "seconds": round(seconds, 3),
           "timestamp": datetime.now().isoformat(timespec="seconds"), **extra}
    if not out.exists():
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            w.writeheader()
            w.writerow(row)
    else:
        with open(out, "r", newline="") as f:
            r = csv.DictReader(f)
            fields = list(r.fieldnames or [])
            prev = list(r) if any(k not in fields for k in row) else None
        if prev is not None:
            fields = list(dict.fromkeys([*fields, *row.keys()]))
            with open(out, "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                w.writeheader()
                w.writerows(prev)
                w.writerow(row)
        else:
            with open(out, "a", newline="") as f:
                csv.DictWriter(f, fieldnames=fields).writerow(row)
    print(f"[sys] {experiment} {config} workers={workers}: {seconds:.1f}s -> {out.name}")


@contextmanager
def timer():
    t = {"start": time.perf_counter()}
    yield t
    t["seconds"] = time.perf_counter() - t["start"]


def setup(desc: str, app: str, extra=None):
    ap = base_parser(desc)
    if extra:
        extra(ap)
    a = ap.parse_args()
    cfg = load_config(a.config)
    spark = get_spark(cfg, a.master, app)
    master = a.master or cfg["spark"]["master"]
    return a, cfg, spark, workers_of(master, a.workers)
