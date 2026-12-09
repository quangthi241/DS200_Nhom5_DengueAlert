"""Kafka producer: phát lại dữ liệu giám sát theo tháng với độ trễ báo cáo, điều khiển tốc độ, khuếch đại ×N.

Ví dụ (VN test 2007–2010, warm-up từ 2001):
  python -m denguealert.streaming.producer --countries VNM --start 2001-01 --end 2010-12 \
      --score-from 2007-01 --rate 500 [--amplify 1] [--dry-run out.jsonl]
Tải nặng (S5): --countries BRA --amplify 5 --rate 5000
"""
from __future__ import annotations

import argparse
import json
import time

import pandas as pd

from ..config import load_config, path
from .messages import iter_messages


class RateLimiter:
    def __init__(self, rate: float):
        self.dt = 1.0 / rate if rate > 0 else 0.0
        self.next = time.perf_counter()

    def wait(self):
        if self.dt:
            now = time.perf_counter()
            if now < self.next:
                time.sleep(self.next - now)
            self.next = max(self.next + self.dt, now - 1.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--countries", nargs="+", default=["VNM"])
    ap.add_argument("--start", default="2001-01")
    ap.add_argument("--end", default="2010-12")
    ap.add_argument("--score-from", default="2007-01")
    ap.add_argument("--rate", type=float, default=500, help="msg/s mục tiêu (0 = không giới hạn)")
    ap.add_argument("--amplify", type=int, default=1)
    ap.add_argument("--dry-run", help="ghi JSONL ra file thay vì gửi Kafka")
    ap.add_argument("--topic-suffix", default="", help="hậu tố topic để mỗi lần đo S5 dùng topic riêng")
    a = ap.parse_args()
    cfg = load_config(a.config)
    m = pd.read_parquet(path(cfg, "processed", "dengue_monthly.parquet"))
    m = m[m["country"].isin(a.countries)]
    cp = path(cfg, "processed", "unit_climate_monthly.parquet")
    clim = pd.read_parquet(cp) if cp.exists() else None
    msgs = iter_messages(m, clim, a.start, a.end, a.score_from, cfg["forecast"]["delay"], a.amplify)
    kc = cfg["kafka"]
    sfx = f".{a.topic_suffix}" if a.topic_suffix else ""
    topic = {"report": kc["topic_reports"] + sfx, "climate": kc["topic_climate"] + sfx}
    rl, n, t0 = RateLimiter(a.rate), 0, time.perf_counter()
    if a.dry_run:
        with open(a.dry_run, "w") as f:
            for msg in msgs:
                msg["sent_ts"] = int(time.time() * 1000)
                f.write(json.dumps(msg) + "\n"); n += 1
    else:
        from kafka import KafkaProducer
        prod = KafkaProducer(bootstrap_servers=kc["bootstrap_servers"], linger_ms=5,
                             value_serializer=lambda v: json.dumps(v).encode(),
                             key_serializer=lambda k: k.encode())
        for msg in msgs:
            rl.wait()
            msg["sent_ts"] = int(time.time() * 1000)
            prod.send(topic[msg["type"]], key=msg["unit_id"], value=msg); n += 1
        prod.flush()
    dt = time.perf_counter() - t0
    print(f"[producer] {n} thông điệp trong {dt:.1f}s ({n / max(dt, 1e-9):.0f} msg/s)")


if __name__ == "__main__":
    main()
