# DengueAlert — Đặc tả thiết kế (nguồn sự thật duy nhất)

*DS200.G11.CN2.TTNT · Nhóm 5 · phiên bản 1.0 · 2026-11-30*

Tài liệu này là **nguồn sự thật duy nhất** cho đề tài N3. Báo cáo (`06_Report/`), mã nguồn (`05_Code/`) và phân công (`TASKS.md`) đều theo tài liệu này. Khi có mâu thuẫn:
- Về phương pháp: theo tài liệu này.
- Về lệnh chạy: theo `05_Code/RUNBOOK.md`.

Muốn đổi một quyết định thì sửa file này trước, ghi vào mục 12 (Nhật ký quyết định), rồi mới sửa code và báo cáo.

---

## 1. Tên đề tài

- **Tiếng Việt:** DengueAlert — Hệ thống dữ liệu lớn cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết từ dữ liệu khí hậu, học chuyển giao liên quốc gia cho Việt Nam và Đông Nam Á.
- **English:** DengueAlert: A Big-Data Early-Warning System for Dengue Outbreak-Threshold Crossings from Climate Data, with Cross-Country Transfer to Vietnam and Southeast Asia.

## 2. Câu hỏi nghiên cứu

| Mã | Câu hỏi | Trả lời bằng |
|---|---|---|
| **RQ1** | Mô hình có đặc trưng khí hậu dự báo **vượt ngưỡng dịch** trước 1, 2, 3 tháng có tốt hơn các baseline mùa vụ (climatology, persistence) không? | E1, E2 |
| **RQ2** | Huấn luyện trước trên các nước giàu dữ liệu (Mỹ Latinh, Thái Lan) có giúp các đơn vị thiếu dữ liệu (tỉnh Việt Nam 1994–2010, Campuchia, Lào, Philippines) không? Cần bao nhiêu năm dữ liệu địa phương thì lợi ích chuyển giao biến mất? | E3 |
| **RQ3** | Pipeline Spark mở rộng thế nào (1→4 luồng `local[N]`), Parquet và partition pruning lợi bao nhiêu, broadcast join so với shuffle join ra sao, streaming đạt độ trễ và thông lượng bao nhiêu? | S1–S5 |

## 3. Dữ liệu (đã kiểm tra 2026-11-30)

| Mã | Nguồn | Vai trò | Kích thước | Giấy phép | URL |
|---|---|---|---|---|---|
| D1 | OpenDengue V1.3.1, Temporal extract | Nhãn (số ca) | zip 55,2 MB → CSV 504 MB, 2.834.996 dòng, 128 nước | CC BY 4.0 (opendengue.org) | `https://raw.githubusercontent.com/OpenDengue/master-repo/main/data/releases/V1.3.1/Temporal_extract_V1_3_1.zip` |
| D2 | NOAA GHCN-Daily `csv/by_year/YYYY.csv` | Khí hậu (big data) | ~1,3 GB/năm; 1993–2024 ≈ 40 GB | CC0 | `s3://noaa-ghcn-pds/csv/by_year/` (công khai, `--no-sign-request`) hoặc `https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_year/2005.csv` |
| D3 | GHCN `ghcnd-stations.txt`, `ghcnd-inventory.txt` | Tọa độ trạm, độ phủ | 11 MB, 35 MB | CC0 | `https://noaa-ghcn-pds.s3.amazonaws.com/ghcnd-stations.txt` |
| D4 | NASA POWER daily point API (T2M, T2M_MAX, T2M_MIN, RH2M, PRECTOTCORR) | Khí hậu bổ sung cho nước đích (có **độ ẩm**), từ 1981 | 1 request/đơn vị | Miễn phí, không key | `https://power.larc.nasa.gov/api/temporal/daily/point?...` |
| D5 | geoBoundaries gbOpen ADM1/ADM2 | Ranh giới → tâm đơn vị hành chính | VNM ADM1 = 64 đơn vị | Public domain / CC BY | `https://www.geoboundaries.org/api/current/gbOpen/{ISO}/{ADM1|ADM2}/` |

**Độ phủ đã đếm thực tế** (OpenDengue Temporal extract):

| Nước | Không gian × thời gian | Số dòng | Năm | Số đơn vị | Vai trò |
|---|---|---|---|---|---|
| **Việt Nam** | Admin1 × tháng | 12.273 | 1994–2010 | 64 | **Đích chính** |
| Việt Nam | Toàn quốc × tuần | 285 | 2016–2024 | 1 | Demo streaming gần hiện tại |
| Campuchia | Admin1 × tháng | 3.680 | 1998–2010 | 24 | Đích phụ |
| Lào | Admin1 × tháng | 2.731 | 1998–2010 | 18 | Đích phụ |
| Philippines | Admin2 × tháng | 9.060 | 1994–2010 | 65 | Đích phụ |
| Malaysia | Admin1 × tháng | 1.944 | 1993–2010 | 10 | Đích phụ |
| Thái Lan | Admin1 × tháng | 27.024 | 1993–2022 | 78 | Nguồn (ĐNÁ) |
| Brazil | Admin2 × tuần / tháng | 1.895.538 / 493.140 | 2001–2024 | 5.517 | Nguồn (Mỹ Latinh) + test thông lượng |
| Colombia | Admin2 × tuần | 199.458 | 2006–2022 | 1.071 | Nguồn |
| Mexico | Admin1 × tuần | 17.492 | 2002–2022 | 32 | Nguồn |
| Peru | Admin2 × tuần | 30.991 | 2000–2023 | 115 | Nguồn |
| Đài Loan | Admin2 × tuần | 7.673 | 1997–2024 | 287 | Nguồn (châu Á) |

**Giới hạn phải nói rõ trong báo cáo:** OpenDengue không có số liệu cấp tỉnh của Việt Nam sau 2010. Toàn bộ đánh giá theo tỉnh là **hồi cứu (1994–2010)**. Phần gần hiện tại chỉ có cấp toàn quốc.

**Lưu trữ:** dữ liệu thô và Parquet **không** đặt trong Google Drive (40 GB sẽ làm nghẽn đồng bộ). Thư mục dữ liệu do biến môi trường `DENGUE_DATA` chỉ định, mặc định `~/dengue_data`. Trên Colab có thể dùng `/content/data` hoặc một Drive riêng.

## 4. Định nghĩa bài toán

### 4.1 Đơn vị và độ phân giải
- **Đơn vị không gian:** `unit_id = ISO_A0 + "|" + full_name` của OpenDengue.
- **Độ phân giải chung: tháng.** Chuỗi tuần được gộp thành tháng theo `calendar_start_date`; một tuần thuộc tháng chứa ngày giữa tuần.
- **Brazil:** dùng Admin2 × tháng. Chỉ giữ đơn vị có trung bình ≥ 5 ca/tháng và ≥ 60 tháng dữ liệu, giới hạn tối đa 1.500 đơn vị nhiều ca nhất (tham số `source.max_units_per_country`).
- **Các nước nguồn khác:** giữ toàn bộ đơn vị đạt cùng ngưỡng lọc.
- **Gộp trùng:** khi một (unit, tháng) có nhiều bản ghi từ nhiều nguồn, ưu tiên `T_res` mịn hơn (tuần > tháng), rồi lấy `dengue_total` lớn nhất.

### 4.2 Ngưỡng dịch (endemic channel)
Với đơn vị u, tháng lịch m, năm y:
- `z = log1p(cases)`.
- `thr[u,y,m] = mean(z[u, y-K..y-1, m]) + k_sigma * sd(z[u, y-K..y-1, m])`, với **K = 5** năm trước, **k_sigma = 2**.
- Cần ≥ 3 năm lịch sử không thiếu; nếu ít hơn thì `thr = NaN` và không gán nhãn.
- **Vượt ngưỡng:** `exceed[u,t] = 1` nếu `z[u,t] > thr[u,t]` **và** `cases[u,t] ≥ min_cases` (mặc định 10).
- **Khởi phát (onset):** `exceed[u,t] = 1` và `exceed[u,t-1] = 0`.
- **Phân tích độ nhạy (E4):** k_sigma ∈ {1,5; 2; 2,5}; dùng ngưỡng theo phân vị 75 thay cho mean + k·sd.

### 4.3 Thông tin có sẵn tại thời điểm dự báo (chống rò rỉ)
- **Gốc dự báo** t là cuối tháng t.
- **Độ trễ báo cáo** `delay` (mặc định **1 tháng**): tại gốc t chỉ biết số ca đến tháng `t - delay`. Khí hậu biết đến hết tháng t.
- **Tầm dự báo** h ∈ {1, 2, 3} tháng (≈ 4, 8, 12 tuần). Nhãn: `y[t,h] = exceed[u, t+h]`.
- Mọi đặc trưng tại gốc t chỉ dùng dữ liệu thỏa điều kiện trên. Có kiểm thử đơn vị bắt buộc (`tests/test_no_leakage.py`).

### 4.4 Đặc trưng (feature store, một dòng = unit × gốc t)

| Nhóm | Đặc trưng |
|---|---|
| Ca bệnh (đã trễ) | `z_lag{d..d+2}` (d = delay), `z_lag12`, `z_clim_target`, `thr_target` (trung bình z và ngưỡng của **tháng đích**, chỉ từ K năm trước), `exceed_lag{d}`, `z_minus_thr_lag{d}` |
| Khí hậu tháng (từ ngày) | `tmean`, `tmax`, `tmin`, `prcp_sum`, `rain_days` (≥1 mm), `max_dry_spell`, `rh_mean` (chỉ khi có POWER) — mỗi biến lấy trễ 0..3 tháng |
| Dị thường khí hậu | `{var}_anom` = giá trị − khí hậu trung bình cùng tháng của đơn vị (tính trên tập train) |
| Lịch và địa lý | `month_sin`, `month_cos`, `abs_lat`, `hemisphere` |
| Chất lượng | `n_stations`, `climate_coverage` (tỷ lệ ngày có số liệu) |

### 4.5 Gán khí hậu cho đơn vị
1. Tâm đơn vị lấy từ geoBoundaries (đối chiếu tên bằng `unidecode` + `rapidfuzz`, kèm file sửa tay `configs/name_crosswalk.csv`).
2. Với mỗi đơn vị, chọn **k = 3 trạm GHCN gần nhất trong bán kính 150 km** có số liệu trong tháng. Trung bình có trọng số nghịch đảo khoảng cách (IDW) → khí hậu ngày của đơn vị → gộp thành tháng.
3. Nếu không có trạm nào trong bán kính thì đánh dấu thiếu. Với nước đích, bù bằng NASA POWER (D4) và ghi cờ `climate_source`.
4. **Ablation E4:** chỉ GHCN, chỉ POWER, hoặc GHCN + POWER.

## 5. Chia dữ liệu (theo thời gian, cố định)

| Miền | Train | Val (chọn ngưỡng, siêu tham số) | Test (chỉ mở 1 lần ở cuối) |
|---|---|---|---|
| Việt Nam (đích) | 1997–2004 | 2005–2006 | 2007–2010 |
| Đích phụ (KHM, LAO, PHL, MYS) | ≤ 2004 | 2005–2006 | 2007–2010 |
| Nguồn (pretrain) | toàn bộ năm ≤ 2006 **và** 2011+ của các nước nguồn | 2005–2006 của nguồn | không dùng |

Nhãn bắt đầu từ năm có đủ 3 năm lịch sử (VN: 1997). **Cổng:** ngưỡng quyết định τ_h và cấu hình mô hình chỉ được chọn trên val. Test chỉ chạy một lần bằng `make_report.py --final`.

## 6. Mô hình

| Mã | Mô hình | Huấn luyện trên | Ghi chú |
|---|---|---|---|
| B0 | Climatology: P(vượt ngưỡng) = tần suất vượt ngưỡng cùng tháng lịch của đơn vị trong train | đích | baseline mùa vụ |
| B1 | Persistence: dự báo = `exceed_lag{d}` | — | |
| B2 | Logistic regression (scikit-learn L2 trong `run_e1`; có bản minh họa Spark MLlib `fit_predict_logreg_spark`) | đích | đặc trưng chuẩn hóa |
| M1 | LightGBM (cục bộ) / Spark `GBTClassifier` | đích | mô hình chính |
| M2 | GRU 12 tháng (PyTorch, Colab) | đích | **tùy chọn**, chỉ làm nếu tuần 6 còn thời gian |
| T0 | M1 pretrain trên nguồn, **zero-shot** trên đích | nguồn | |
| T1 | M1 pretrain trên nguồn → **fine-tune** trên đích (`init_model`, learning rate nhỏ hơn) | nguồn + đích | đề xuất chính |
| T2 | M1 **gộp** nguồn + đích, trọng số mẫu đích w ∈ {1, 5, 10} | nguồn + đích | |

Mỗi tầm h có một mô hình riêng. Seed ∈ {0, 1, 2}; báo cáo trung bình ± độ lệch chuẩn.

**Đường cong hiệu quả dữ liệu (RQ2):** dùng k ∈ {1, 2, 3, 5, 8} năm train gần nhất của đích (cửa sổ kết thúc 2004). So sánh M1 (chỉ dữ liệu đích) với T1 tại từng k.

**Nguồn trong E3:** (a) chỉ Mỹ Latinh (BRA, COL, MEX, PER); (b) Mỹ Latinh + Thái Lan + Đài Loan; (c) chỉ châu Á (THA, TWN).

## 7. Đánh giá

**Chỉ số theo từng tầm h** (trên các dòng có nhãn):
- PR-AUC (**chỉ số chính**), ROC-AUC, Brier score.
- F1, precision, recall tại τ_h chọn trên val (tối đa F1).

**Chỉ số theo sự kiện** (theo onset):
- **Detection rate:** tỷ lệ onset có ít nhất một cảnh báo đúng ở bất kỳ h nào.
- **Mean lead time** = trung bình theo onset t0 của `max{h : p[t0-h, h] ≥ τ_h}`; bằng 0 nếu bỏ lỡ.
- **False alarms per unit-year:** số dự báo vượt ngưỡng sai, chia cho số unit-năm.

**Đường cong chi phí:** `cost = C_miss·FN + C_alarm·FP` với tỷ lệ C_miss/C_alarm ∈ {1, 2, 5, 10}. Với mỗi tỷ lệ, chọn τ tối ưu trên val rồi áp lên test.

**Khoảng tin cậy:** bootstrap khối theo (unit, năm), 1.000 lần, CI 95%.

**Skill so với baseline:** `PR-AUC_model - PR-AUC_B0`, kiểm định bằng paired bootstrap.

## 8. Thí nghiệm

| Mã | Nội dung | Đầu ra (file → bảng/hình trong báo cáo) |
|---|---|---|
| **E0** | Kiểm toán dữ liệu: độ phủ theo nước/đơn vị/năm, tỷ lệ thiếu, số onset, độ phủ trạm, tỷ lệ ghép tên | `outputs/e0/*.csv` → Bảng thống kê dữ liệu, Hình độ phủ |
| **E1** | B0, B1, B2 trên VN + đích phụ, h = 1..3 | `outputs/preds/E1_*.parquet` |
| **E2** | M1 (+M2 tùy chọn) trên đích, 3 seed | `outputs/preds/E2_*.parquet` |
| **E3** | T0, T1, T2 × nguồn (a, b, c) + đường cong hiệu quả dữ liệu | `outputs/preds/E3_*.parquet`, `outputs/preds/E3_{M1k,T1k}_*.parquet` |
| **E4** | Ablation: bỏ khí hậu, GHCN/POWER, delay ∈ {0, 1, 2}, k_sigma, SHAP | `outputs/preds/E4_*.parquet`, `outputs/e4/shap_t1_h1.csv` |
| **S1** | GHCN CSV → Parquet (phân vùng `year`/`country`): thời gian, dung lượng, 1/2/4 luồng (`local[N]`) | `outputs/sys/s1.csv` |
| **S2** | Truy vấn 1 nước × 1 thập kỷ: CSV vs Parquet vs Parquet + pruning | `outputs/sys/s2.csv` |
| **S3** | Spatial join trạm → đơn vị: broadcast vs shuffle; 1/2/4 luồng (`local[N]`) | `outputs/sys/s3.csv` |
| **S4** | Xây feature store: 1/2/4 luồng (`local[N]`), speedup, hiệu suất | `outputs/sys/s4.csv` |
| **S5** | Streaming: Kafka replay (VN test 2007–2010 + Brazil tuần ×N để đo tải) → Structured Streaming → điểm số → sink; đo msg/s, p50/p95 latency | `outputs/sys/s5.csv` |

Định dạng file dự đoán chung (`outputs/preds/{exp}_{model}_{source}_{seed}.parquet`): `unit_id, country, origin, horizon, target_month, y_true, p, split, model, exp, seed, source, k_years`.

`make_report.py` đọc toàn bộ `outputs/` và sinh `06_Report/tables/*.tex` cùng `06_Report/figures/*.pdf`. **Không gõ tay số nào vào báo cáo.**

### 8.1 Hợp đồng file giữa code và báo cáo

- Mỗi file `tables/*.tex` **chỉ chứa các dòng thân bảng**: các ô cách nhau bằng `&`, mỗi dòng kết thúc bằng `\\`. Phần header nằm trong báo cáo, báo cáo nạp file bằng `\tabinput`.
- Khi file chưa tồn tại, báo cáo hiển thị dòng `[--]` màu đỏ (dùng `\IfFileExists`).
- Số thập phân dùng **dấu phẩy** theo kiểu Việt Nam (0,742). CI viết dạng `0,742 {\scriptsize[0,70--0,78]}`.

| File | Cột theo thứ tự |
|---|---|
| `tab_e0_coverage.tex` | Nước & Vai trò & Độ phân giải & Năm & Số đơn vị & Số unit-tháng có nhãn & Số onset & Độ phủ khí hậu |
| `tab_main.tex` (VN test) | Mô hình & PR-AUC h=1 & PR-AUC h=2 & PR-AUC h=3 & ROC-AUC (TB 3 tầm) & Brier (TB 3 tầm) |
| `tab_event.tex` (VN test) | Mô hình & Detection rate & Lead time TB (tháng) & FA (h=1) / unit-năm & FA (hợp 3 tầm) / unit-năm & F1@τ (h=1) |
| `tab_transfer.tex` | Thiết lập & Nguồn & PR-AUC h=1 & h=2 & h=3 & Δ so với M1 (h=1) |
| `tab_seasia.tex` (đích phụ) | Nước & B0 & M1 & T1 (PR-AUC h=1) & Số onset |
| `tab_ablation.tex` | Biến thể & PR-AUC h=1 & h=2 & h=3 & Δ so với đầy đủ (h=1) |
| `tab_sys.tex` | Thí nghiệm & Cấu hình & Luồng (`local[N]`) & Thời gian (s) & Speedup & Hiệu suất |
| `tab_stream.tex` | Tốc độ mục tiêu (msg/s) & Đạt được (msg/s) & p50 (ms) & p95 (ms) & Lag tối đa (s) |

| Hình | Nội dung |
|---|---|
| `fig_coverage.pdf` | Heatmap độ phủ dữ liệu theo nước × năm |
| `fig_e3_curve.pdf` | Đường cong hiệu quả dữ liệu: PR-AUC theo k năm của đích, M1 so với T1 |
| `fig_cost_curve.pdf` | Chi phí theo tỷ lệ C_miss/C_alarm |
| `fig_leadtime.pdf` | Phân bố lead time theo mô hình |
| `fig_shap.pdf` | SHAP: top 15 đặc trưng của T1, h=1 |
| `fig_scaling.pdf` | Speedup S1/S3/S4 theo số luồng (`local[N]`) |
| `fig_vn_map.pdf` | Bản đồ xác suất vượt ngưỡng các tỉnh VN tại một tháng test |

## 9. Kiến trúc hệ thống

```
[D1 OpenDengue CSV]──┐
[D2 GHCN by_year CSV]─┼─► ingest/ (tải, kiểm tra checksum) ──► raw/
[D3 stations/inv]    ─┤
[D4 POWER API]       ─┤
[D5 geoBoundaries]   ─┘
            │
            ▼  Spark batch (jobs/)
  ghcn_to_parquet ─► ghcn_parquet/ (year=, country=)
  dengue_normalize ─► dengue_monthly.parquet  + thresholds/labels
  unit_centroids ─► units.parquet (unit_id, lat, lon, match_score)
  station_unit_join ─► unit_station_map.parquet (k=3, ≤150 km, IDW weights)
  climate_monthly ─► unit_climate_monthly.parquet
  build_features ─► features/ (country=, horizon=)
            │
            ▼  models/ (pandas/LightGBM hoặc Spark MLlib)
  train_eval ─► outputs/preds/*.parquet ─► evaluation/ ─► make_report ─► 06_Report/tables
            │
            ▼  streaming/
  Kafka producer (replay theo tháng, có delay) ─► topic dengue.reports, climate.daily
  Spark Structured Streaming: cập nhật feature theo unit ─► chấm điểm mô hình đã lưu
  ─► topic dengue.alerts + Parquet sink ─► dashboard (Streamlit)
```

Hạ tầng: Spark 3.5 (local[N] trên laptop hoặc standalone 1 master + 2–3 worker qua Docker), Kafka (Docker, KRaft), Python 3.11, LightGBM, PyTorch (Colab, tùy chọn), Streamlit + Plotly.

## 10. Sản phẩm bàn giao

1. Mã nguồn `05_Code/` chạy được từ đầu đến cuối bằng `RUNBOOK.md`, có kiểm thử.
2. Báo cáo LaTeX `06_Report/main.pdf`, theo template CS315.
3. Dashboard Streamlit: bản đồ nguy cơ, biểu đồ lead time, SHAP, đường cong chi phí, bảng thông lượng.
4. Slide thuyết trình `07_Slides/` và video demo 3–5 phút.

## 11. Rủi ro và phương án dự phòng

| Rủi ro | Kích hoạt khi | Phương án |
|---|---|---|
| Ghép tên tỉnh thất bại | < 56/64 tỉnh VN ghép được tự động | Sửa tay `name_crosswalk.csv` (64 dòng, khoảng 1 giờ) |
| Trạm GHCN VN quá thưa | `climate_coverage` < 0,6 ở > 30% tỉnh | Dùng POWER làm nguồn chính cho đích, GHCN cho nguồn và benchmark hệ thống |
| Quá ít onset ở test VN | < 40 onset | Gộp đích phụ (KHM, LAO, PHL, MYS) vào tập test ĐNÁ; báo cáo riêng VN là kết quả phụ |
| Máy không đủ chạy 40 GB | S1 > 3 giờ | Giảm còn 1997–2024 cho các nước liên quan (lọc theo tiền tố mã trạm); ghi vào `outputs/budget.md` |
| GRU (M2) không kịp | tuần 6 chưa xong M1/T1 | Bỏ M2, nói rõ trong báo cáo |

## 12. Nhật ký quyết định
| Ngày | Quyết định | Lý do |
|---|---|---|
| 2026-11-30 | Độ phân giải chung là tháng; h = 1..3 tháng | VN cấp tỉnh chỉ có số liệu tháng |
| 2026-11-30 | Đích chính VN 1994–2010, đánh giá hồi cứu | OpenDengue không có VN cấp tỉnh sau 2010 |
| 2026-11-30 | POWER làm nguồn khí hậu bổ sung | GHCN VN chỉ có ~17 trạm; POWER có độ ẩm, từ 1981, API không cần key |
| 2026-11-30 | Chi tiết bổ sung khi viết báo cáo: ngưỡng ghép tên fuzzy = 90; trọng số IDW = 1/max(d, 1 km)²; tuần gán vào tháng theo ngày giữa tuần (start + 3 ngày); T1 fine-tune với learning rate bằng 1/2 và early stopping trên val của đích; trạng thái streaming lưu bằng `applyInPandasWithState` | Cố định để code và báo cáo khớp nhau |
| 2026-11-30 | E4 (ablation) chạy trên **val VN 2005–2006**, không chạm test | Giữ nguyên cổng test |
| 2026-11-30 | IDW tính trên giá trị **tháng** của từng trạm (3 trạm gần nhất có ≥ 50% số ngày trong tháng) | Giảm khối lượng join, ổn định hơn so với IDW theo ngày |
| 2026-11-30 | Bộ lọc `min_cases`/`max_units_per_country` chỉ áp cho nước **nguồn**; nước đích giữ mọi đơn vị | Không làm méo tập đánh giá |
| 2026-11-30 | File dự đoán có thêm cột `onset_target` | Cần để tính lead time theo sự kiện |
| 2026-11-30 | Biến thể nhãn trong E4 (k_sigma 1,5/2,5, p75) làm đổi tỷ lệ dương, nên **không so sánh trực tiếp PR-AUC** với nhãn mặc định. Cột Δ của các dòng này dùng **lift** = (PR-AUC − tỷ lệ dương) so với lift của cấu hình đầy đủ, đánh dấu (*); kèm lead time | PR-AUC phụ thuộc tỷ lệ dương |
| 2026-11-30 | SHAP tính trên val VN; Philippines có cả đơn vị Admin1 và Admin2 nên cần tải ranh giới cả hai cấp | Theo hiện trạng dữ liệu |
| 2026-12-16 | Bổ sung quy đổi chỉ số cấp tháng (`tab_monthly_bench.tex`, $\tau_{\text{Youden}}$ chọn trên val, BSS so với B0) và bảng đối chiếu định vị với hệ thống quốc tế (`tab_ext_bench`, thêm 4 tài liệu tham khảo) | Không huấn luyện lại, tính từ dự đoán test đóng băng ngày 10/12 |
| 2026-12-29 | Rà soát theo `REVIEW_DO_AN.md`: bổ sung cột cảnh báo sai hợp cả 3 tầm (`false_alarms_any_horizon_per_unit_year`) vào `tab_event.tex` (6 cột), sửa lỗi `combine_sources` thiếu `climate_coverage`/`n_stations` ở dòng thuần POWER, tách `ghcn_parquet_bench` khỏi dữ liệu mô hình, cách ly `make_report` không `--final` vào `val_preview/`, lưu `cols_T1_{source}.json` riêng, cập nhật `run_s5.sh` mặc định nguồn `c` và chờ rút backlog, thêm lọc `run_tag`/`#` cho dashboard, và chỉnh sửa toàn bộ diễn giải vượt bằng chứng trong báo cáo LaTeX | Giữ nguyên kết quả mô hình và cổng test đã mở; chỉ thêm cột tính lại từ dự đoán đóng băng |
| 2026-12-29 | Đồng bộ đặc tả lần 2 (`worker` → `luồng local[N]`, B2 scikit-learn, E3/E4 đầu ra thật), sửa vòng chờ backlog `run_s5.sh` theo dõi dòng mới nhất + `START_LINE` + báo lỗi khi timeout, khôi phục mẫu dữ liệu và thêm `06_Report/val_preview/` vào `.gitignore`, ghi rõ note tái lập `combine_sources` (kết quả báo cáo sinh từ commit `aad5b61`) | Theo kiểm tra lần 2 (mục 0) trong `REVIEW_DO_AN.md` |
