#!/usr/bin/env bash
# S1/S3/S4: chạy lại các job với 1, 2, 4 luồng (local[N]) để vẽ đường speedup.
# Benchmark S1/S2 ghi vào processed/ghcn_parquet_bench để không trộn vào ghcn_parquet của mô hình.
# Dùng:  bash scripts/run_scaling.sh [năm_đầu năm_cuối]   (mặc định 2001 2010 để vừa laptop)
set -euo pipefail
Y0=${1:-2001}; Y1=${2:-2010}
for N in 1 2 4; do
  python -m denguealert.jobs.ghcn_to_parquet   --master "local[$N]" --years "$Y0" "$Y1" --out ghcn_parquet_bench --tag "csv->parquet $Y0-$Y1"
  python -m denguealert.jobs.bench_query       --master "local[$N]" --country VNM --years "$Y0" "$Y1" --parquet ghcn_parquet_bench
  python -m denguealert.jobs.station_unit_join --master "local[$N]" --join broadcast
  python -m denguealert.jobs.station_unit_join --master "local[$N]" --join shuffle
  python -m denguealert.jobs.climate_monthly   --master "local[$N]" --join broadcast
  python -m denguealert.jobs.build_features    --master "local[$N]"
done
echo "Xong. Kết quả: \$DENGUE_DATA/outputs/sys/s1..s4.csv"
