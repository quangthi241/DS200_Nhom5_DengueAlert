# N3 — DengueAlert: Cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết từ dữ liệu khí hậu

*Bản ghi chú khảo sát đề tài ban đầu (không đính kèm thư mục nghiên cứu gốc trong repo nộp); đã được thay thế bởi đặc tả chính thức `../04_Design/DESIGN_N3_DengueAlert.md`. Dữ liệu được kiểm tra lại trực tiếp ngày 2026-11-30: tải bản OpenDengue V1.3.1 về và đếm từng dòng, đọc inventory trạm NOAA GHCN.*

## 0. Tình trạng dữ liệu (đã kiểm tra 2026-11-30)

| Nguồn | Kích thước | Nội dung | Giấy phép / truy cập | Trạng thái |
|---|---|---|---|---|
| **OpenDengue V1.3.1**: Temporal extract | zip 55,2 MB → CSV **504 MB, 2.834.996 dòng, 128 quốc gia** | Số ca sốt xuất huyết theo đơn vị hành chính × tuần/tháng/năm | **CC BY 4.0** theo trang opendengue.org. Repo GitHub không có file LICENSE | ✅ tải trực tiếp, không cần tài khoản |
| OpenDengue: Spatial extract | zip 55,0 MB → CSV 503 MB, 2.823.035 dòng | Như trên, ưu tiên độ phân giải không gian | như trên | ✅ |
| **NOAA GHCN-Daily** (AWS Open Data) | ~1,3 GB/năm CSV; 20 năm ≈ 26 GB | Nhiệt độ, mưa theo ngày, toàn cầu | CC0 | ✅ S3 công khai, không cần tài khoản |
| GHCN, riêng Việt Nam | 56 trạm; **16 trạm còn đo TMAX tới ≥2024**, 17 trạm có số liệu phủ 2000–2010 | | | ⚠️ thưa so với 63 tỉnh |
| NASA POWER / Open-Meteo (thời tiết dạng lưới, tùy chọn) | API theo tọa độ | Nhiệt độ, độ ẩm, mưa theo ngày | Miễn phí, không cần key (*chưa xác minh trong phiên này*) | (chưa xác minh) |

Lệnh tải:
```bash
curl -LO https://raw.githubusercontent.com/OpenDengue/master-repo/main/data/releases/V1.3.1/Temporal_extract_V1_3_1.zip
curl -LO https://raw.githubusercontent.com/OpenDengue/master-repo/main/data/releases/V1.3.1/Spatial_extract_V1_3_1.zip
aws s3 cp --no-sign-request s3://noaa-ghcn-pds/csv/by_year/2015.csv .   # lặp qua các năm
curl -O https://noaa-ghcn-pds.s3.amazonaws.com/ghcnd-stations.txt
```

### ⚠️ Phát hiện quan trọng: độ phủ dữ liệu Việt Nam

| Việt Nam trong OpenDengue | Số dòng | Giai đoạn | Số đơn vị |
|---|---|---|---|
| Cấp tỉnh (Admin1) × tháng | 12.273 | **1994–2010** | 64 tỉnh |
| Toàn quốc × tuần | 285 | 2016–2024 | 1 |
| Toàn quốc × tháng | 75 | 2011–2025 | 1 |
| Toàn quốc × năm | 54 | 1960–2022 | 1 |

→ **Số liệu cấp tỉnh của Việt Nam chỉ có đến năm 2010**. Sau 2010 chỉ còn số liệu toàn quốc. Vì vậy không thể làm "dự báo theo tỉnh cho năm 2025" chỉ bằng dữ liệu mở.

Dữ liệu dày lại nằm ở nước khác. Đây chính là phần "big data" và là cơ sở cho hướng học chuyển giao:

| Quốc gia | Độ phân giải | Số dòng | Giai đoạn | Số đơn vị |
|---|---|---|---|---|
| Brazil | huyện × tuần | 1.895.538 | 2013–2024 | 5.517 |
| Brazil | huyện × tháng | 493.140 | 2001–2013 | 5.054 |
| Colombia | huyện × tuần | 199.458 | 2006–2022 | 1.071 |
| Thái Lan | tỉnh × tháng | 27.024 | 1993–2022 | 78 |
| Đài Loan | huyện × tuần | 7.673 | 1997–2024 | 287 |
| Campuchia / Lào / Philippines | tỉnh × tháng | 2.700–9.000 | 1994–2010 | 18–65 |

---

## 1. Vấn đề
Sốt xuất huyết là bệnh lưu hành ở Việt Nam, với các đợt dịch lớn theo mùa (như năm 2017, 2019, 2022). Trung tâm Kiểm soát bệnh tật (CDC) các tỉnh phải quyết định hằng tuần nơi phun hóa chất, diệt lăng quăng và chuẩn bị giường bệnh. Họ cần **cảnh báo trước vài tuần khi số ca sắp vượt ngưỡng dịch**, chứ không chỉ một con số dự báo.

Các nghiên cứu dự báo sốt xuất huyết gần đây (2025–2026) có ba hạn chế:
- Hầu hết chỉ làm cho một quốc gia, một mô hình, và đánh giá bằng RMSE trên số ca. RMSE thưởng cho việc đoán sát giá trị trung bình, nhưng không cho biết ngành y tế có được cảnh báo kịp hay không.
- Không công bố code, không dùng pipeline phân tán.
- Không chuyển giao mô hình giữa các nước, trong khi đó đúng là tình huống của các nước thiếu dữ liệu như Việt Nam.

## 2. Mục tiêu
Xây dựng hệ thống Spark kết hợp **2,8 triệu bản ghi ca bệnh của 128 nước** (OpenDengue) với **hàng chục GB dữ liệu thời tiết theo ngày** (NOAA GHCN). Hệ thống phải:
- (i) dự báo xác suất **vượt ngưỡng dịch** trước 4, 8 và 12 tuần;
- (ii) đo xem tri thức học từ nước giàu dữ liệu (Brazil, Colombia, Thái Lan) chuyển sang Việt Nam và Đông Nam Á được bao nhiêu;
- (iii) mô phỏng luồng báo cáo giám sát hằng tuần qua Kafka để phát cảnh báo.

## 3. Điểm mới
1. **Đánh giá theo quyết định thay vì theo RMSE.** Đo precision/recall của sự kiện vượt ngưỡng, số tuần báo trước (lead time) và đường cong chi phí theo ngân sách cảnh báo (số lần phun thuốc có thể chi trả).
2. **Học chuyển giao giữa các quốc gia.** Huấn luyện trước trên chuỗi dày (Brazil 5.517 huyện theo tuần, Colombia, Thái Lan 78 tỉnh, 30 năm), sau đó tinh chỉnh trên 64 tỉnh Việt Nam (1994–2010) và các nước ĐNÁ. Vẽ đường cong "cần bao nhiêu năm dữ liệu địa phương thì mô hình chuyển giao hết có lợi".
3. **Kho đặc trưng khí hậu Spark dùng lại được.** Các cửa sổ trễ 1–12 tuần của nhiệt độ, mưa, độ ẩm và số ngày khô liên tiếp được tính một lần từ GHCN rồi ghép không gian với đơn vị hành chính. Đây là phần tốn kém mà các bài báo không chia sẻ.

## 4. Dữ liệu
- **Nhãn:** OpenDengue V1.3.1 (CC BY 4.0), 2,83 triệu dòng, 1 GB CSV.
- **Đặc trưng:** NOAA GHCN-Daily 2000–2024 (CC0), khoảng 26–33 GB CSV, hàng trăm triệu quan trắc.
- **Ánh xạ trạm → đơn vị hành chính:** `ghcnd-stations.txt` (tọa độ) và ranh giới hành chính GADM/geoBoundaries.
- **Tùy chọn:** NASA POWER (thời tiết dạng lưới) để bù cho các tỉnh không có trạm GHCN.

## 5. Phương pháp

```
GHCN by_year CSV (S3) ──► Spark: QC trạm, xử lý thiếu, đổi đơn vị ──► Parquet (country/year)
                                   │
OpenDengue CSV ──► chuẩn hóa tuần/tháng, ngưỡng dịch ──┤
                                   ▼
              Spatial join trạm↔đơn vị hành chính (broadcast vs shuffle)
                                   ▼
          Kho đặc trưng trễ (window functions 1–12 tuần) ──► Parquet
                                   ▼
 Baseline: seasonal-naive, ngưỡng endemic channel, hồi quy logistic
 SOTA:     LightGBM/GBT (Spark MLlib), LSTM/TCN; tham chiếu TREA-Net
 Đề xuất:  pretrain Brazil+Colombia+Thái Lan → fine-tune VN/ĐNÁ
                                   ▼
 Kafka replay báo cáo tuần (có độ trễ báo cáo) ──► Structured Streaming ──► alert engine ──► dashboard
```

- **Ngưỡng dịch:** dùng "endemic channel" (trung bình + 2 độ lệch chuẩn theo tuần/tháng của 5 năm trước), là cách WHO/PAHO thường dùng.
- **Chống rò rỉ dữ liệu:** chia train/test theo thời gian. Khi replay phải tôn trọng độ trễ báo cáo, tức ca của tuần t chỉ được biết vào tuần t+2.

## 6. Đánh giá
- **Mô hình:**
  - Precision/recall/F1 cho sự kiện vượt ngưỡng ở tầm 4/8/12 tuần.
  - Lead time trung bình, số cảnh báo sai mỗi tỉnh mỗi năm.
  - Brier score, độ hiệu chỉnh xác suất.
  - Skill so với seasonal-naive.
  - Đường cong chuyển giao: train từ đầu so với pretrain + fine-tune, theo số năm dữ liệu VN.
  - RMSE chỉ là chỉ số phụ.
- **Hệ thống:** tốc độ quét GHCN (GB/s), chi phí spatial join (broadcast vs shuffle), thời gian xây kho đặc trưng ở 1/2/4 worker (speedup, hiệu suất mở rộng), lợi ích partition pruning của Parquet, độ trễ end-to-end của replay hằng tuần.

## 7. Sản phẩm
Dashboard gồm:
- Bản đồ nguy cơ theo tỉnh/huyện, có trạng thái cảnh báo.
- Biểu đồ lead time: mỗi cảnh báo phát ra lúc nào so với thời điểm dịch bùng thật.
- Dải giải thích yếu tố khí hậu (SHAP: đặc trưng trễ nào đẩy nguy cơ lên).
- Đường cong chi phí theo ngân sách cảnh báo.
- Bảng thông lượng của pipeline.

---

## 8. Gắn với học phần
| Nội dung môn | Dùng ở đâu |
|---|---|
| HDFS/Parquet, MapReduce/Spark | Nén ~30 GB CSV GHCN thành Parquet phân vùng, window functions |
| Missing data, cleaning | Trạm GHCN mất số liệu, đổi vị trí; ca bệnh báo thiếu hoặc báo muộn |
| KNN | Nội suy thời tiết cho tỉnh không có trạm (KNN theo khoảng cách địa lý) |
| Cross-validation | CV theo thời gian (rolling origin) |
| Linear/logistic regression | Baseline dự báo ca và xác suất vượt ngưỡng |
| Streaming | Kafka replay báo cáo giám sát hằng tuần |
| Danh sách gợi ý của thầy | Time series, Anomaly detection (bùng dịch = bất thường) |

## 9. Bài báo tham khảo
| Bài | ID | Code | Vai trò |
|---|---|---|---|
| OpenDengue: A global dataset of publicly available dengue case count data | Sci Data, DOI 10.1038/s41597-024-03120-7 | github.com/OpenDengue/master-repo | Bài mô tả dữ liệu, các sai lệch cần xử lý |
| TREA-Net: Transferable Residual Epidemiological Adaptation Network for Dengue Incidence | arXiv:2607.26854 | **không có code** | SOTA gần nhất với ý tưởng chuyển giao, mục tiêu mở rộng nếu còn thời gian |
| Climate-Driven Dengue Forecasting in Bangladesh: Division-Specific Feature-Set Design | arXiv:2604.18642 | **không có code** | Baseline thiết kế đặc trưng khí hậu |
| *(nên bổ sung)* Các nghiên cứu sốt xuất huyết–khí hậu ở Việt Nam, ví dụ dự báo theo tỉnh dùng mô hình học sâu | (chưa xác minh) | | Bối cảnh Việt Nam cho phần Vấn đề |

## 10. Rủi ro & xử lý
| Rủi ro | Mức | Xử lý |
|---|---|---|
| **VN chỉ có số liệu tỉnh 1994–2010** | Cao | Đặt bài toán là "hồi cứu + chuyển giao": đánh giá theo tỉnh trên VN 1994–2010 và các nước ĐNÁ; số liệu toàn quốc theo tuần 2016–2024 dùng cho demo gần hiện tại. **Nói rõ giới hạn này ngay trong bản đăng ký** |
| Trạm GHCN ở VN thưa (khoảng 16–17 trạm) | Trung bình | Nội suy KNN; bổ sung NASA POWER dạng lưới (kiểm tra tuần 1) |
| Báo thiếu, báo muộn, định nghĩa ca bệnh khác nhau giữa các nước | Trung bình | Lọc theo `case_definition_standardised`, chuẩn hóa theo dân số, replay có độ trễ |
| Lệch miền Brazil → Việt Nam (khí hậu, hệ thống giám sát) | Trung bình | Chính là câu hỏi nghiên cứu: báo cáo cả trường hợp chuyển giao *không* giúp ích |
| Dữ liệu nhãn "chỉ" 1 GB | Thấp–TB | Phần lớn dữ liệu nằm ở phía thời tiết (~30 GB) và phép ghép không gian–thời gian, nói rõ trong bài |
| Cần hiểu biết dịch tễ (ngưỡng, độ trễ) | Thấp | Dùng endemic channel chuẩn WHO/PAHO, không tự chế ngưỡng |

## 11. Phân công 10 tuần
| Tuần | Tấn – Data/Spark | Thi – Streaming/hệ thống | Thu – Mô hình | Lâm – Phân tích + dashboard |
|---|---|---|---|---|
| 1 | Tải OpenDengue + GHCN 1 năm, EDA độ phủ; **go/no-go** | Spark + Kafka (Docker) | Đọc OpenDengue paper, định nghĩa ngưỡng | Kiểm tra NASA POWER, ranh giới hành chính |
| 2–3 | GHCN 2000–2024 → Parquet, QC trạm | Benchmark CSV vs Parquet | Baseline seasonal-naive, logistic | Ánh xạ trạm → đơn vị, nội suy KNN |
| 4–5 | Kho đặc trưng trễ (window) | Spatial join broadcast/shuffle, 1→4 worker | GBT/LightGBM theo nước | Phân tích lead time |
| 6–7 | Hỗ trợ ablation | Kafka replay có độ trễ báo cáo | Pretrain Brazil/Colombia/Thái → fine-tune VN | SHAP, đường cong chi phí |
| 8 | | Đo latency end-to-end | Đường cong chuyển giao theo số năm | Dashboard |
| 9–10 | Báo cáo, slide, demo — cả nhóm | | | |

**Go/no-go tuần 1:**
- Ghép được ít nhất 40/64 tỉnh VN với trạm thời tiết hoặc ô lưới.
- Baseline seasonal-naive chạy được trên Thái Lan và VN.

Nếu không đạt thì chuyển sang N1 hoặc N9.

## 12. Điểm khả thi
| Tiêu chí (1–10) | Điểm | Ghi chú |
|---|---|---|
| Dữ liệu sẵn sàng | 6,5 | Tải ngay, CC BY 4.0 + CC0; nhưng VN cấp tỉnh chỉ đến 2010 |
| Phù hợp môn | 8 | Join lớn, window, missing data, streaming |
| Khả thi 10 tuần | 7 | Không cần GPU; khó ở dịch tễ và ghép không gian |
| Ứng dụng / VN | 9,5 | Bài toán y tế công cộng thật, quyết định hằng tuần ở cấp tỉnh |
| Tính mới | 8,5 | Chuyển giao liên quốc gia + đánh giá theo ngưỡng |
| **Tổng có trọng số** | **7,8** | (Trước khi kiểm tra trực tiếp: 7,35; giấy phép đã rõ hơn nhưng độ phủ VN kém hơn dự kiến) |
