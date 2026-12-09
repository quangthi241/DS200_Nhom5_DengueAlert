"""S5 — tổng hợp thông lượng/độ trễ của một lần chạy streaming -> outputs/sys/s5.csv.

  achieved_rate = tổng numInputRows / tổng thời gian các batch có dữ liệu (từ progress_<tag>.jsonl)
  p50/p95 latency = phân vị của latency_ms (scored_ts - sent_ts) trong alerts của tag
  max_lag_s = độ trễ lớn nhất (giây)

CLI:  python -m denguealert.streaming.bench --run-tag 500 --target-rate 500
"""
from __future__ import annotations

import argparse
import csv
import json

import numpy as np
import pandas as pd

from ..config import load_config, path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--run-tag", required=True)
    ap.add_argument("--target-rate", type=float, required=True)
    a = ap.parse_args()
    cfg = load_config(a.config)
    al = pd.read_parquet(path(cfg, "outputs", "stream", "alerts"))
    al = al[al["run_tag"] == a.run_tag]
    rows, secs = 0, 0.0
    pf = path(cfg, "outputs", "stream", f"progress_{a.run_tag}.jsonl")
    seen = set()
    for line in open(pf):
        pr = json.loads(line)
        if pr["batchId"] in seen or not pr.get("numInputRows"):
            continue
        seen.add(pr["batchId"])
        rows += pr["numInputRows"]
        secs += pr["durationMs"].get("triggerExecution", 0) / 1000
    lat = al["latency_ms"].to_numpy()
    rec = {"target_rate": a.target_rate, "achieved_rate": rows / secs if secs else np.nan,
           "p50_ms": float(np.percentile(lat, 50)) if len(lat) else np.nan,
           "p95_ms": float(np.percentile(lat, 95)) if len(lat) else np.nan,
           "max_lag_s": float(lat.max() / 1000) if len(lat) else np.nan, "n_alerts": len(al)}
    out = path(cfg, "outputs", "sys", "s5.csv", mkdir=True)
    new = not out.exists()
    with open(out, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rec))
        if new:
            w.writeheader()
        w.writerow(rec)
    print(f"[S5] {rec}")


if __name__ == "__main__":
    main()
