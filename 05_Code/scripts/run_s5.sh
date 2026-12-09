#!/usr/bin/env bash
# S5: đo streaming ở nhiều tốc độ. Cần Kafka đang chạy (docker compose up -d kafka) và đã có mô hình T1 (E3).
# Dùng:  bash scripts/run_s5.sh [nguồn=b]
set -euo pipefail
SRC=${1:-b}
for RATE in 200 1000 5000; do
  AMP=$(( RATE >= 5000 ? 5 : 1 ))
  python -m denguealert.streaming.stream_score --master "local[4]" --source "$SRC" --run-tag "$RATE" --topic-suffix "r$RATE" &
  SP=$!; sleep 40                        # chờ Spark khởi động và tải package Kafka
  python -m denguealert.streaming.producer --countries VNM --start 2001-01 --end 2010-12 \
         --score-from 2007-01 --rate "$RATE" --amplify "$AMP" --topic-suffix "r$RATE"
  sleep 30; kill -INT "$SP"; wait "$SP" || true
  python -m denguealert.streaming.bench --run-tag "$RATE" --target-rate "$RATE"
done
