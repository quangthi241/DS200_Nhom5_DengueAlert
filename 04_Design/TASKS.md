# DengueAlert — Phân công & tiêu chí hoàn thành

*10 tuần. Mỗi việc có **tiêu chí "xong"** kiểm tra được. Lệnh chạy cụ thể nằm trong `05_Code/RUNBOOK.md`; phương pháp theo `DESIGN_N3_DengueAlert.md`.*

| Thành viên | Vai trò chính | Phụ trách mã nguồn |
|---|---|---|
| **Trần Trọng Tấn** (25210334) | Data engineer / Spark batch | `ingest/`, `jobs/`, S1–S4 |
| **Lê Quang Thi** (25210337) | Hệ thống / Streaming | `docker/`, `streaming/`, S5, cụm Spark |
| **Vỏ Cẩm Thu** (25210342) | Mô hình | `labels.py`, `features.py`, `models/`, E1–E3 |
| **Nguyễn Quang Lâm** (25210289) | Phân tích, đánh giá, dashboard, báo cáo | `evaluation/`, `report/`, `dashboard/`, E0, E4 |

## Lịch theo tuần

| Tuần | Tấn | Thi | Thu | Lâm | Mốc kiểm tra |
|---|---|---|---|---|---|
| 1 | Tải D1, D3, GHCN 2005; chạy `dengue_normalize` | Docker: Kafka + Spark (1 master, 2 worker) chạy được | Đọc spec §4–6; chạy `pytest` | E0 bản nháp: độ phủ VN, số onset theo split | **Go/no-go** (xem dưới) |
| 2 | Tải GHCN 1993–2024; `ghcn_to_parquet` (S1) | Benchmark S2 (CSV vs Parquet) | `labels` + `features` trên VN thật | Ghép tên tỉnh: `unit_centroids` + crosswalk | ≥ 56/64 tỉnh ghép tự động |
| 3 | `station_unit_join` (S3), `climate_monthly` | Đo 1/2/4 worker cho S1, S3 | E1: B0, B1, B2 | Tải POWER cho 64 tỉnh + đích phụ | Bảng E1 (val) |
| 4 | `build_features` cho nguồn + đích (S4) | `producer.py` replay VN test | E2: M1 LightGBM, 3 seed | `metrics.py` trên E1/E2; đường cong chi phí | Bảng E2 (val) |
| 5 | Hỗ trợ dữ liệu nguồn (Brazil lọc 1.500 đơn vị) | `stream_score.py` chấm điểm model đã lưu | E3: T0, T1, T2 × nguồn a/b/c | Phân tích lead time | T1 chạy xong ít nhất 1 nguồn |
| 6 | Tối ưu phân vùng, file size | S5: đo throughput/latency ở 3 mức tải | E3: đường cong hiệu quả dữ liệu (k năm) | E4 ablation + SHAP | Quyết định có làm M2 GRU không |
| 7 | Viết mục Dữ liệu + Hệ thống của báo cáo | Dashboard: panel thông lượng | (tùy chọn) M2 GRU trên Colab | Dashboard: bản đồ, lead time, chi phí | Dashboard demo được |
| 8 | Chạy lại toàn bộ từ đầu theo RUNBOOK | Kịch bản demo streaming | Chốt cấu hình trên val | `make_report.py --final` (mở test **1 lần**) | Mọi ô `[--]` đã có số |
| 9 | Báo cáo: Phương pháp | Báo cáo: Kiến trúc + S5 | Báo cáo: Kết quả mô hình | Báo cáo: Tóm tắt, Kết luận, rà soát | PDF bản nháp đầy đủ |
| 10 | Slide + quay video demo — cả nhóm | | | | Nộp |

## Go/no-go cuối tuần 1

- [ ] `pytest` pass (trừ test Spark bị skip trên máy không có Java).
- [ ] VN: ≥ 40 onset trong test 2007–2010 (nếu thiếu, gộp đích phụ theo spec §11).
- [ ] Docker Kafka + Spark chạy được trên ít nhất 1 máy.
- [ ] Tải được GHCN 1 năm và chuyển sang Parquet.

Không đạt mục nào → họp nhóm, dùng phương án ở spec §11.

## Quy tắc chung

1. Chỉ chọn ngưỡng τ và cấu hình trên **val**. Test chỉ mở bằng `make_report.py --final` ở tuần 8.
2. Không gõ tay số vào báo cáo; mọi bảng do `make_report.py` sinh ra.
3. Mọi quyết định cắt giảm (ít năm hơn, bỏ M2…) ghi vào `outputs/budget.md` và nêu lại trong báo cáo.
4. Đổi phương pháp → sửa `DESIGN_N3_DengueAlert.md` §12 trước.
5. Dữ liệu và venv **không** để trong Google Drive.
