# RUNBOOK — DengueAlert

Chạy theo **đúng thứ tự** dưới đây. Mọi lệnh chạy từ thư mục `05_Code/`, với venv đã kích hoạt và hai biến môi trường sau:

```bash
export DENGUE_DATA=~/dengue_data          # NGOÀI Google Drive, cần ~60 GB trống
export PYTHONPATH=src                     # hoặc: pip install -e .
```

Mọi file kết quả nằm trong `$DENGUE_DATA/{raw,processed,outputs,models}`. Riêng `make_report` ghi vào `../06_Report/tables` và `../06_Report/figures`.

Khi RUNBOOK và spec mâu thuẫn:
- Về **lệnh chạy**: theo RUNBOOK.
- Về **phương pháp**: theo spec.

---

## 0. Cài đặt (một lần)

```bash
# Python 3.11, venv đặt ngoài Drive
uv venv ~/venvs/dengue --python 3.11 && source ~/venvs/dengue/bin/activate
uv pip install -e ".[all]"                 # + ".[gru]" nếu làm M2 (Colab GPU)
# Java 17 cho Spark (macOS)
brew install openjdk@17 && export JAVA_HOME=$(/usr/libexec/java_home -v 17)
# Hạ tầng Kafka + Spark (máy có Docker)
cd docker && docker compose up -d --build && cd ..
```

## 1. Kiểm tra bắt buộc trước khi chạy (go/no-go tuần 1)

Làm lần lượt. Mục nào không đạt thì **dừng và sửa**.

- [ ] `pytest -q`: 26 test pass không cần Java (`test_spark_jobs.py` bị **skip** nếu thiếu Java). Trên máy có Java phải pass cả **28 test**.
- [ ] `java -version` báo 17 (hoặc 11), và `python -c "import pyspark; print(pyspark.__version__)"` báo 3.5.x.
- [ ] `df -h $DENGUE_DATA` còn ≥ 60 GB.
- [ ] `docker compose ps`: kafka và spark-master đang `running`; Spark UI ở http://localhost:8080 thấy 2 worker.
- [ ] Sau bước 3: Việt Nam có ≥ 40 onset trong test. Đã kiểm chứng là có **117**.

## 2. Tải dữ liệu (D1–D5)

| Lệnh | Kết quả | Thời gian ước tính |
|---|---|---|
| `python -m denguealert.ingest.download_opendengue` | `raw/opendengue/Temporal_extract_V1_3_1.csv` (504 MB) | 1 phút |
| `python -m denguealert.ingest.download_ghcn --meta-only` | `raw/ghcn/ghcnd-stations.txt`, `ghcnd-inventory.txt` | 1 phút |
| `python -m denguealert.ingest.download_ghcn --years 1993 2024` | `raw/ghcn/by_year/YYYY.csv`, khoảng 40 GB | 1–4 giờ (có resume: chạy lại lệnh nếu bị ngắt) |
| `python -m denguealert.ingest.download_boundaries --iso VNM KHM LAO MYS THA TWN MEX --level ADM1` | `raw/boundaries/*_ADM1.geojson` | 1 phút |
| `python -m denguealert.ingest.download_boundaries --iso BRA COL PER PHL --level ADM2` | `raw/boundaries/*_ADM2.geojson` | 2–5 phút |

- **PHL** có cả đơn vị Admin1 và Admin2, nên tải ranh giới cả hai cấp.
- Nếu có AWS CLI, tải GHCN nhanh hơn bằng:
  ```bash
  aws s3 sync --no-sign-request s3://noaa-ghcn-pds/csv/by_year/ $DENGUE_DATA/raw/ghcn/by_year/ --exclude "*" --include "199[3-9].csv" --include "20*.csv"
  ```

## 3. Ca bệnh, nhãn, tâm đơn vị, khí hậu POWER, E0

```bash
python -m denguealert.jobs.dengue_normalize --master local[4]     # Spark; hoặc bản pandas: python -m denguealert.normalize
python -m denguealert.labels                                      # processed/labels.parquet
python -m denguealert.jobs.unit_centroids                         # processed/units.parquet + outputs/e0/name_matching.csv
#   -> mở outputs/e0/name_matching.csv; đơn vị lat trống: thêm dòng vào configs/name_crosswalk.csv rồi chạy lại
python -m denguealert.ingest.download_power --sleep 1.0           # ~200 đơn vị đích, ~5–10 phút; cache ở raw/power/
python -m denguealert.experiments.run_e0                          # outputs/e0/*.csv
```

Kết quả mong đợi cho VN (đã kiểm chứng): 64 đơn vị, 9.969 unit-tháng có nhãn, 316 onset; test có 3.036 unit-tháng có nhãn và 117 onset.

## 4. Khí hậu GHCN (Spark) và feature store

```bash
# Chuyển GHCN sang Parquet. Bản dùng cho mô hình chỉ cần các nước của đề tài:
python -m denguealert.jobs.ghcn_to_parquet --master local[4] --years 1993 2024 \
       --countries VNM KHM LAO PHL MYS THA TWN BRA COL MEX PER
python -m denguealert.jobs.station_unit_join --master local[4] --join broadcast   # processed/unit_station_map.parquet
python -m denguealert.jobs.climate_monthly  --master local[4]                     # processed/unit_climate_monthly_ghcn.parquet
python -m denguealert.jobs.combine_climate --mode both                            # processed/unit_climate_monthly.parquet
python -m denguealert.experiments.run_e0                                          # chạy lại để có cột "độ phủ khí hậu"
# Feature store, chọn MỘT trong hai cách:
python -m denguealert.jobs.build_features --master local[4]                       # Spark -> processed/features/
python -m denguealert.features                                                    # pandas -> processed/features.parquet
```

- **Kiểm tra:** `unit_climate_monthly.parquet` phải có ≥ 90% unit-tháng của VN có `tmean`. Nếu dưới 60% ở hơn 30% số tỉnh thì dùng POWER làm nguồn chính (spec §11): `combine_climate --mode power`.
- **Ghi chú tái lập (bản sửa `combine_sources`):** Kết quả hiện tại trong báo cáo (`outputs/preds/`, `outputs/e0/`, `tab_e0_coverage.tex`) được dựng từ dữ liệu trước bản sửa `combine_sources` (commit `aad5b61`, khi 388 dòng thuần POWER của VN còn để trống `climate_coverage`). Vì `climate_coverage` và `n_stations` là đặc trưng đầu vào trong `models/cols.json`, việc dựng lại khí hậu/đặc trưng và huấn luyện lại bằng mã mới có thể làm thay đổi nhẹ kết quả mô hình và nâng độ phủ E0 của VN từ `96%` lên `100%`. Do cổng test đã mở ngày 10/12, nhóm giữ nguyên kết quả đã đóng băng.
- Các bước E1–E4 tự đọc `features.parquet`. Nếu không có file đó thì tự dùng thư mục Spark `features/`.

## 5. Thí nghiệm mô hình (E1–E4)

| Bước | Lệnh | Đầu ra | Ước tính (laptop 8 nhân) |
|---|---|---|---|
| E1 | `python -m denguealert.experiments.run_e1` | `outputs/preds/E1_{B0,B1,B2}_-_0.parquet` | < 1 phút |
| E2 | `python -m denguealert.experiments.run_e2` (+ `--with-gru` nếu làm M2) | `E2_M1_-_{0,1,2}.parquet` | 1–3 phút |
| E3 | `python -m denguealert.experiments.run_e3 --groups a b c --curve-source b` | `E3_{T0,T1,T2,M1k,T1k}_{a,b,c}_{seed}.parquet`; `models/T0_*`, `T1_{grp}_h{h}.txt`, `cols_T1_{grp}.json`, `cols.json`, `taus_T1_{grp}.json` | 30–90 phút (nguồn Brazil lớn). Chạy thử trước: `--groups c --seeds 0` |
| E4 | `python -m denguealert.experiments.run_e4 --shap-source b` | `E4_M1-{variant}_-_0.parquet` (chỉ VN, chỉ val), `outputs/e4/shap_t1_h1.csv` | 5–10 phút |
| Báo cáo (val) | `python -m denguealert.report.make_report` | `../06_Report/val_preview/tables/*.tex`, `val_preview/figures/*.pdf` (không ghi đè bản test) | 1–3 phút |

**Ghi chú về E4:**
- Biến thể `climate_ghcn`, `climate_power`, `climate_both` cần cả hai file `unit_climate_monthly_ghcn.parquet` và `unit_climate_monthly_power.parquet`.
- Có thể chọn biến thể riêng: `--variants full no_climate delay0 delay2`.

Sau mỗi lần chạy lại, mở `06_Report` và biên dịch để xem bảng:
```bash
cd ../06_Report && latexmk -xelatex main.tex
```

## 6. Hệ thống: S1–S4 (đo mở rộng 1/2/4 luồng `local[N]`)

```bash
bash scripts/run_scaling.sh 2001 2010       # mỗi lần chạy thêm dòng vào outputs/sys/s1..s4.csv
```

Script này chạy cho N = 1, 2, 4:
- `ghcn_to_parquet` (S1)
- `bench_query --country VNM` (S2: CSV, Parquet, Parquet + pruning; mỗi loại 3 lần)
- `station_unit_join --join broadcast|shuffle` và `climate_monthly` (S3)
- `build_features` (S4)

**Muốn số S1 "big data" thật:** chạy thêm 1 lần trên toàn bộ năm, không lọc nước:
```bash
python -m denguealert.jobs.ghcn_to_parquet --master local[4] --years 1993 2024 --tag "toàn cầu 1993-2024"
```

**Trên cụm Docker:** dùng `--master spark://localhost:7077 --workers 2` (cờ `--workers` ghi đúng số worker vào log).

## 7. Streaming: S5

Cần có Kafka đang chạy và mô hình `models/T1_c_h{1,2,3}.txt` từ E3 (nhóm nguồn `c` chốt trên val).

```bash
# Terminal 1: bộ chấm điểm (mặc định nguồn c)
python -m denguealert.streaming.stream_score --master local[4] --source c --run-tag demo
# Terminal 2: phát lại VN (warm-up 2001–2006, chấm điểm từ 2007)
python -m denguealert.streaming.producer --countries VNM --start 2001-01 --end 2010-12 --score-from 2007-01 --rate 200
# Dừng terminal 1 (Ctrl+C), rồi tổng hợp:
python -m denguealert.streaming.bench --run-tag demo --target-rate 200
# Đo đủ 3 mức tải (200, 1000, 5000 msg/s; mức 5000 khuếch đại ×5; mặc định nguồn c):
bash scripts/run_s5.sh c
```

- Kết quả: `outputs/stream/alerts/` (Parquet), topic `dengue.alerts`, `outputs/sys/s5.csv`.
- Lần đầu chạy, Spark tải package `spark-sql-kafka-0-10_2.12:3.5.1` nên cần mạng.
- Muốn chạy lại từ đầu: xoá `outputs/stream/checkpoint_<tag>`.
- Kiểm tra nhanh không cần Kafka: `producer --dry-run /tmp/msgs.jsonl`.

## 8. Dashboard

```bash
streamlit run src/denguealert/dashboard/app.py
```

Mặc định chỉ hiện val. Chỉ bật ô "Hiện test" sau bước 9.

## 9. Chốt kết quả: mở test MỘT lần (tuần 8)

1. Chốt cấu hình trên val và ghi vào `outputs/budget.md`.
2. Chạy:
   ```bash
   python -m denguealert.report.make_report --final
   cd ../06_Report && latexmk -xelatex main.tex
   ```
3. Sau đó **không được** đổi cấu hình rồi chạy `--final` lại. Nếu buộc phải chạy lại, ghi lý do vào `budget.md` và nêu trong báo cáo.

---

## Chạy trên Google Colab

Xem `notebooks/README.md`. Tóm tắt:
- Colab có sẵn Java. Cài thêm bằng `pip install pyspark==3.5.1 lightgbm rapidfuzz unidecode shap pyyaml`.
- Đặt `DENGUE_DATA=/content/data`. Colab không có Docker, nên S5 chạy ở máy có Docker.

## Bảng file đầu ra → bảng/hình trong báo cáo

| File | Sinh bởi | Bảng / hình |
|---|---|---|
| `outputs/e0/coverage.csv`, `coverage_by_year.csv` | run_e0 | `tab_e0_coverage`, `fig_coverage` |
| `outputs/preds/E1_*`, `E2_*`, `E3_*` | run_e1/e2/e3 | `tab_main`, `tab_event`, `tab_transfer`, `tab_seasia`, `fig_cost_curve`, `fig_leadtime`, `fig_vn_map` |
| `outputs/preds/E3_M1k_*`, `E3_T1k_*` (exp = `E3curve`) | run_e3 | `fig_e3_curve` |
| `outputs/preds/E4_*`, `outputs/e4/shap_t1_h1.csv` | run_e4 | `tab_ablation`, `fig_shap` |
| `outputs/sys/s1–s4.csv` | jobs/* | `tab_sys`, `fig_scaling` |
| `outputs/sys/s5.csv` | streaming/bench | `tab_stream` |

## Xử lý sự cố

| Triệu chứng | Cách xử lý |
|---|---|
| `JAVA_HOME is not set` / `Unable to locate a Java Runtime` | Cài openjdk@17 và đặt `JAVA_HOME` (mục 0), hoặc chạy trên Colab/Docker |
| Spark `OutOfMemoryError` ở `ghcn_to_parquet` | Giảm số năm mỗi lần (`--years 1993 2000`, rồi `2001 2010`, …; ghi chế độ overwrite theo phân vùng); tăng `spark.driver_memory` trong config |
| `applyInPandas` báo lỗi schema | Bảng khí hậu có cột toàn NaN ở đơn vị đầu tiên. Chạy lại `combine_climate`, hoặc dùng bản pandas `python -m denguealert.features` |
| Tải GHCN bị ngắt | Chạy lại đúng lệnh; file `.part` sẽ được tải tiếp |
| POWER trả 429/503 | Tăng `--sleep 3`; file đã tải nằm trong cache, chạy lại không tốn request |
| E3 quá chậm | Thử trước `--groups c --seeds 0 --skip-curve`; giảm `units.max_units_per_country` (ghi vào `budget.md`) |
| Kafka: producer không kết nối được | `docker compose ps`; từ host dùng `localhost:9092`, từ container dùng `kafka:29092` |
| `make_report` không sinh bảng nào | Chưa có file trong `outputs/preds`; xem log của run_e* |
| LightGBM chiếm hết CPU | Chỉnh `lightgbm.num_threads` trong `configs/default.yaml` |
