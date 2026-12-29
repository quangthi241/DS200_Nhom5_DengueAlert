#!/usr/bin/env bash
# S5: đo streaming ở nhiều tốc độ. Cần Kafka đang chạy (docker compose up -d kafka) và đã có mô hình T1 (E3).
# Dùng:  bash scripts/run_s5.sh [nguồn=c]
set -euo pipefail
SRC=${1:-c}
DATA_DIR="${DENGUE_DATA:-$HOME/dengue_data}"
for RATE in 200 1000 5000; do
  AMP=$(( RATE >= 5000 ? 5 : 1 ))
  PROG="$DATA_DIR/outputs/stream/progress_${RATE}.jsonl"
  python -m denguealert.streaming.stream_score --master "local[4]" --source "$SRC" --run-tag "$RATE" --topic-suffix "r$RATE" &
  SP=$!; sleep 40                        # chờ Spark khởi động và tải package Kafka
  python -m denguealert.streaming.producer --countries VNM --start 2001-01 --end 2010-12 \
         --score-from 2007-01 --rate "$RATE" --amplify "$AMP" --topic-suffix "r$RATE"
  # Chờ cho tới khi backlog rút hết (đã có batch >0 dòng, sau đó 3 batch liên tiếp =0 dòng; tối đa 300s)
  python - "$PROG" <<'PY'
import json, pathlib, sys, time
pf = pathlib.Path(sys.argv[1])
deadline = time.time() + 300
seen_data = False
idle_batches = 0
last_batch = -1
while time.time() < deadline:
    if pf.exists():
        for line in pf.read_text(encoding="utf-8").splitlines():
            try:
                pr = json.loads(line)
            except json.JSONDecodeError:
                continue
            bid = pr.get("batchId", -1)
            if bid <= last_batch:
                continue
            last_batch = bid
            if pr.get("numInputRows", 0) > 0:
                seen_data = True
                idle_batches = 0
            elif seen_data:
                idle_batches += 1
        if seen_data and idle_batches >= 3:
            break
    time.sleep(2)
PY
  kill -INT "$SP"; wait "$SP" || true
  python -m denguealert.streaming.bench --run-tag "$RATE" --target-rate "$RATE"
done
