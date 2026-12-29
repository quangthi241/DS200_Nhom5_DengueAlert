#!/usr/bin/env bash
# S5: đo streaming ở nhiều tốc độ. Cần Kafka đang chạy (docker compose up -d kafka) và đã có mô hình T1 (E3).
# Dùng:  bash scripts/run_s5.sh [nguồn=c]
set -euo pipefail
SRC=${1:-c}
DATA_DIR="${DENGUE_DATA:-$HOME/dengue_data}"
DRAIN_TIMEOUT=${DRAIN_TIMEOUT:-300}
IDLE_POLLS=${IDLE_POLLS:-3}
for RATE in 200 1000 5000; do
  AMP=$(( RATE >= 5000 ? 5 : 1 ))
  PROG="$DATA_DIR/outputs/stream/progress_${RATE}.jsonl"
  START_LINE=$(wc -l < "$PROG" 2>/dev/null || echo 0)
  python -m denguealert.streaming.stream_score --master "local[4]" --source "$SRC" --run-tag "$RATE" --topic-suffix "r$RATE" &
  SP=$!; sleep 40                        # chờ Spark khởi động và tải package Kafka
  python -m denguealert.streaming.producer --countries VNM --start 2001-01 --end 2010-12 \
         --score-from 2007-01 --rate "$RATE" --amplify "$AMP" --topic-suffix "r$RATE"
  # Chờ tới khi backlog rút hết: đọc từ START_LINE (bỏ qua dòng của lần chạy trước),
  # đã thấy ít nhất 1 dòng numInputRows > 0 và sau đó bản ghi mới nhất rỗng (numInputRows == 0)
  # trong IDLE_POLLS lần liên tiếp (Spark giữ nguyên batchId khi rảnh). Quá DRAIN_TIMEOUT -> báo lỗi.
  if ! python - "$PROG" "$START_LINE" "$DRAIN_TIMEOUT" "$IDLE_POLLS" <<'PY'
import json, pathlib, sys, time

pf = pathlib.Path(sys.argv[1])
seen_lines = int(sys.argv[2])
timeout_s = float(sys.argv[3])
idle_target = int(sys.argv[4])

deadline = time.time() + timeout_s
seen_data = False
idle_lines = 0
last_batch = None
last_rows = None

while time.time() < deadline:
    if pf.exists():
        lines = pf.read_text(encoding="utf-8").splitlines()
        new_lines = lines[seen_lines:]
        if new_lines:
            seen_lines = len(lines)
            for line in new_lines:
                try:
                    pr = json.loads(line)
                except json.JSONDecodeError:
                    continue
                last_batch = pr.get("batchId")
                last_rows = pr.get("numInputRows", 0)
                if last_rows > 0:
                    seen_data = True
                    idle_lines = 0
                elif seen_data:
                    idle_lines += 1
            if seen_data and idle_lines >= idle_target:
                sys.exit(0)
    time.sleep(2)

print(
    f"[drain] Hết thời gian chờ {timeout_s:.0f}s (seen_data={seen_data}, "
    f"idle_lines={idle_lines}/{idle_target}, last_batch={last_batch}, last_rows={last_rows})",
    file=sys.stderr,
)
sys.exit(1)
PY
  then
    kill -INT "$SP" || true; wait "$SP" || true
    echo "[run_s5] LỖI: backlog chưa rút hết trong ${DRAIN_TIMEOUT}s ở mức RATE=${RATE}, dừng để tránh cắt mất dữ liệu." >&2
    exit 1
  fi
  kill -INT "$SP"; wait "$SP" || true
  python -m denguealert.streaming.bench --run-tag "$RATE" --target-rate "$RATE"
done
