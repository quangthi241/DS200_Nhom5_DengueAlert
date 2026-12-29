# DengueAlert — mã nguồn (DS200 · Nhóm 5 · đề tài N3)

Hệ thống dữ liệu lớn cảnh báo sớm **vượt ngưỡng dịch sốt xuất huyết** trước 1–3 tháng, dùng dữ liệu khí hậu. Có thêm học chuyển giao liên quốc gia sang Việt Nam và Đông Nam Á.

- Phương pháp: theo `../04_Design/DESIGN_N3_DengueAlert.md` (nguồn sự thật duy nhất).
- Lệnh chạy từng bước: theo **`RUNBOOK.md`**.
- Phân công: `../04_Design/TASKS.md`.

## Cấu trúc

```
05_Code/
├── configs/default.yaml        # mọi tham số của spec (K, k_sigma, delay, split, nguồn a/b/c, …)
├── configs/name_crosswalk.csv  # sửa tay tên đơn vị không ghép được tự động
├── docker/                     # Kafka (KRaft) + Spark standalone (1 master, 2 worker)
├── scripts/run_scaling.sh      # S1–S4 với 1/2/4 luồng (local[N])
├── scripts/run_s5.sh           # S5 streaming ở 3 mức tải (mặc định nguồn c)
├── src/denguealert/
│   ├── config.py               # đọc YAML, ${DENGUE_DATA}, quy tắc split
│   ├── normalize.py            # OpenDengue -> chuỗi tháng/đơn vị (tham chiếu pandas)
│   ├── labels.py               # endemic channel, exceed, onset (spec §4.2)
│   ├── climate.py              # ngày -> tháng, IDW k trạm, gộp GHCN + POWER (spec §4.5)
│   ├── features.py             # feature store, chống rò rỉ (spec §4.3–4.4)
│   ├── ingest/                 # tải D1–D5 (resume, kiểm tra kích thước, cache POWER)
│   ├── jobs/                   # job Spark: ghcn_to_parquet (S1), bench_query (S2),
│   │                           #   station_unit_join + climate_monthly (S3), dengue_normalize,
│   │                           #   build_features (S4), unit_centroids, combine_climate
│   ├── models/                 # baselines (B0–B2), gbm (M1, T0, T1, T2), gru (M2, tùy chọn)
│   ├── experiments/            # run_e0 … run_e4 -> outputs/preds/*.parquet
│   ├── evaluation/metrics.py   # PR-AUC, lead time, cảnh báo sai, chi phí, bootstrap khối
│   ├── report/make_report.py   # sinh ../06_Report/tables/*.tex + figures/*.pdf (spec §8.1)
│   ├── streaming/              # producer (Kafka), stream_score (applyInPandasWithState), bench (S5)
│   └── dashboard/app.py        # Streamlit
├── tests/                      # pytest (chống rò rỉ, nhãn, metric, bảng báo cáo, streaming = batch)
└── notebooks/README.md         # luồng chạy trên Colab
```

Bản tham chiếu pandas và job Spark **dùng chung một hàm** (`compute_labels`, `build_unit_features` được gọi trong `applyInPandas`). Vì vậy kết quả hai đường giống nhau, và kiểm thử pandas cũng bảo đảm cho Spark.

## Quy tắc bắt buộc

1. **Dữ liệu và môi trường Python để NGOÀI Google Drive.** Đặt `export DENGUE_DATA=~/dengue_data` (khoảng 60 GB trống) và tạo venv ở `~/venvs/dengue`.
2. **Cổng val/test:**
   - Ngưỡng τ, nguồn tốt nhất, trọng số w đều chọn trên val.
   - `make_report.py --final` (mở test) chỉ chạy **một lần**, ở tuần 8.
   - E4 luôn báo cáo trên val.
3. **Không gõ tay số vào báo cáo.** Mọi bảng và hình do `make_report.py` sinh ra.
4. **Ghi lại mọi cắt giảm** (ít năm GHCN hơn, bỏ M2, …) vào `$DENGUE_DATA/outputs/budget.md`.

## Đã kiểm chứng trên dữ liệu thật (2026-11-30, bản pandas)

OpenDengue V1.3.1, sáu nước VNM, KHM, LAO, PHL, MYS, THA:

| Nước | Đơn vị | Unit-tháng có nhãn | Onset | Train / Val / Test (có nhãn) | Onset train / val / test |
|---|---|---|---|---|---|
| Việt Nam | 64 | 9.969 | 316 | 5.469 / 1.464 / 3.036 | 164 / 35 / 117 |
| Philippines | 80 | 7.438 | 402 | 3.394 / 1.376 / 2.668 | 115 / 82 / 205 |
| Campuchia | 24 | 2.816 | 80 | 1.118 / 561 / 1.137 | 32 / 12 / 36 |
| Lào | 18 | 2.083 | 80 | 864 / 420 / 799 | 25 / 13 / 42 |
| Malaysia | 10 | 1.584 | 113 | 840 / 240 / 444 | 66 / 15 / 26 |
| Thái Lan (nguồn) | 78 | 24.216 | 745 | 18.804 / 1.764 / — | 534 / 8 / — |

- Tỷ lệ vượt ngưỡng ở VN: train 5,9%, val 3,4%, test 9,1%.
- Ghép tên tỉnh VN với geoBoundaries: **64/64** (63 khớp chính xác, Hà Tây ánh xạ qua crosswalk về Hà Nội).

## Trạng thái thực thi (cập nhật 2026-12-29)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Dữ liệu đầy đủ (GHCN 1993–2024, POWER, ranh giới 10 nước, nguồn BRA/COL/MEX/PER/TWN) | Đã chạy | 1.987/1.988 đơn vị có tâm; VN 64/64 tỉnh, `tmean` đủ 100% sau bù POWER |
| Job Spark batch (`S1`–`S4`, `dengue_normalize`, `climate_monthly`, `build_features`) | Đã chạy | Chạy bằng `local[1/2/4]` trên Spark 3.5; kiểm thử Spark đạt |
| Mô hình & thực nghiệm (`E0`–`E4`), mở cổng test (`make_report --final`) | Đã chạy | Hoàn tất ngày 2026-12-10; `tab_monthly_bench` bổ sung 2026-12-16; `tab_event` thêm cột FA hợp 3 tầm 2026-12-29 |
| Streaming Kafka `S5` (`run_s5.sh c`) & Dashboard (`dashboard/app.py`) | Đã chạy | Ổn định ở 200 msg/s, trần 1.188,6 msg/s; dashboard có lọc `run_tag` và ẩn đơn vị `#k` |
| M2 GRU (tùy chọn) | Đã bỏ | Theo `budget.md` (đặc tả §11); giữ `models/gru.py` tham khảo, chưa đánh giá |
| Kiểm thử `pytest` | 28/28 đạt | Bao gồm cả kiểm thử Spark và kiểm thử không rò rỉ |

## Ghi chú thực thi (khác biệt nhỏ so với câu chữ spec, cùng ý nghĩa)

- `z_clim_m` trong spec được cài là `z_clim_target`: trung bình z cùng tháng lịch của **tháng đích**, chỉ tính trên K năm trước. Có thêm `thr_target`, cũng chỉ dùng các năm trước.
- IDW được áp trên **giá trị tháng của từng trạm**: chọn k = 3 trạm gần nhất có coverage ≥ 50% trong tháng, trọng số 1/max(d, 1 km)². Cách này khớp với "k trạm gần nhất có số liệu trong tháng".
- Lọc đơn vị (≥ 5 ca/tháng, ≥ 60 tháng, tối đa 1.500/nước) chỉ áp cho **nước nguồn**. Nước đích giữ toàn bộ đơn vị.
- Dữ liệu nguồn bỏ các năm 2007–2010 (trùng giai đoạn test của đích), theo spec §5.
- Biến thể nhãn trong E4 (k_sigma, p75) làm đổi tỷ lệ dương, nên PR-AUC giữa các biến thể này chỉ so sánh tương đối.
