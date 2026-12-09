# Bản đăng ký đề tài — Nhóm 5 (dán vào sheet)

*Theo `04_Design/DESIGN_N3_DengueAlert.md`. Số liệu dữ liệu đã đếm thực tế ngày 2026-11-30.*

**Tên đề tài:** DengueAlert — Hệ thống dữ liệu lớn cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết từ dữ liệu khí hậu, học chuyển giao liên quốc gia cho Việt Nam và Đông Nam Á

---

**1. Vấn đề**

Sốt xuất huyết lưu hành ở Việt Nam, với các đợt dịch lớn theo mùa. Mỗi tuần, CDC tỉnh phải quyết định nơi phun hóa chất, diệt lăng quăng và chuẩn bị giường bệnh, nên họ cần được **cảnh báo trước vài tuần khi số ca sắp vượt ngưỡng dịch**. Các nghiên cứu dự báo gần đây có ba hạn chế:
- Chủ yếu làm cho một nước, một mô hình, và đánh giá bằng RMSE trên số ca. Chỉ số này không cho biết ngành y tế có được cảnh báo kịp hay không.
- Không chia sẻ pipeline xử lý dữ liệu khí hậu.
- Không chuyển giao giữa các nước, trong khi Việt Nam thiếu dữ liệu chi tiết.

**2. Mục tiêu**

Xây dựng hệ thống Spark + Kafka kết hợp **2,83 triệu bản ghi ca bệnh của 128 nước** (OpenDengue) với **~40 GB dữ liệu thời tiết theo ngày** (NOAA GHCN, 1993–2024) và NASA POWER, nhằm:
- (i) dự báo xác suất vượt ngưỡng dịch trước 1, 2, 3 tháng cho 64 tỉnh Việt Nam và các nước ĐNÁ;
- (ii) đo lợi ích của học chuyển giao từ các nước giàu dữ liệu (Brazil, Colombia, Thái Lan…);
- (iii) mô phỏng luồng báo cáo giám sát qua Kafka để phát cảnh báo;
- (iv) đánh giá cả mô hình lẫn hệ thống.

**3. Điểm mới**

1. **Đánh giá theo quyết định:** thay RMSE bằng precision/recall của sự kiện vượt ngưỡng (endemic channel), số tháng báo trước (lead time) và đường cong chi phí theo ngân sách cảnh báo.
2. **Học chuyển giao liên quốc gia:** pretrain trên Mỹ Latinh/Thái Lan, fine-tune trên Việt Nam. Vẽ đường cong "cần bao nhiêu năm dữ liệu địa phương thì chuyển giao hết có lợi".
3. **Kho đặc trưng khí hậu Spark dùng lại được:** nén GHCN thành Parquet phân vùng, ghép trạm với tỉnh bằng KNN–IDW, tính đặc trưng trễ 0–3 tháng; benchmark broadcast so với shuffle join và speedup 1→4 worker.

**4. Dữ liệu**

| Nguồn | Quy mô | Giấy phép |
|---|---|---|
| OpenDengue V1.3.1 | 2.834.996 dòng, 128 nước. VN: 64 tỉnh × tháng (1994–2010) và toàn quốc × tuần (2016–2024). Brazil: 5.517 huyện × tuần | CC BY 4.0 |
| NOAA GHCN-Daily | ~1,3 GB/năm × 32 năm ≈ 40 GB | CC0 |
| NASA POWER | Nhiệt độ, độ ẩm, mưa theo ngày từ 1981 | Miễn phí |
| geoBoundaries | Ranh giới hành chính | Public domain |

Tất cả tải trực tiếp, không cần tài khoản.

**5. Phương pháp**

- **Pipeline:** tải dữ liệu → Spark làm sạch và nén Parquet → ghép trạm với tỉnh (KNN–IDW) → kho đặc trưng → mô hình → Kafka + Structured Streaming chấm điểm → dashboard.
- **Nhãn:** vượt ngưỡng endemic channel (TB + 2σ của 5 năm trước). Chống rò rỉ bằng độ trễ báo cáo 1 tháng.
- **Mô hình:**
  - Baseline: climatology, persistence, logistic regression.
  - SOTA: LightGBM/GBT (Spark MLlib).
  - Đề xuất: LightGBM pretrain liên quốc gia rồi fine-tune trên Việt Nam (so sánh với zero-shot và huấn luyện gộp có trọng số).

**6. Đánh giá**

- **Mô hình:**
  - PR-AUC (chỉ số chính), ROC-AUC, Brier, F1 ở mỗi tầm 1/2/3 tháng.
  - Theo sự kiện: detection rate, lead time trung bình, số cảnh báo sai trên mỗi tỉnh-năm.
  - Đường cong chi phí.
  - CI 95% bằng block bootstrap.
- **Hệ thống:** thời gian và dung lượng CSV so với Parquet, lợi ích partition pruning, broadcast so với shuffle join, speedup và hiệu suất 1→4 worker, thông lượng (msg/s) và độ trễ p50/p95 của streaming.

**7. Sản phẩm**

- Dashboard Streamlit: bản đồ nguy cơ các tỉnh, biểu đồ lead time, giải thích SHAP (yếu tố khí hậu nào làm tăng nguy cơ), đường cong chi phí, bảng thông lượng.
- Mã nguồn có kiểm thử.
- Báo cáo và video demo.

---
**Giới hạn (nêu trung thực):** dữ liệu mở cấp tỉnh của Việt Nam chỉ có đến năm 2010, nên phần đánh giá theo tỉnh là hồi cứu. Phần gần hiện tại (2016–2024) chỉ có số liệu cấp toàn quốc.
