# DengueAlert — Dàn ý slide (12–15 phút, 17 slide chính + 2 phụ lục Q&A)

| # | Slide | Nội dung | Nguồn số liệu |
|---|---|---|---|
| 1 | Tiêu đề | Tên đề tài, Nhóm 5, GVHD | — |
| 2 | Vấn đề | Sốt xuất huyết ở VN, quyết định phun thuốc hằng tuần ở cấp tỉnh; RMSE không trả lời câu hỏi "có được báo kịp không" | Báo cáo §1 |
| 3 | Mục tiêu & RQ1–RQ3 | 3 câu hỏi nghiên cứu | Spec §2 |
| 4 | Dữ liệu | OpenDengue 2,83M dòng / 128 nước; GHCN ~40 GB; POWER; **giới hạn: VN cấp tỉnh chỉ đến 2010** | `tab_e0_coverage`, `fig_coverage` |
| 5 | Kiến trúc | Sơ đồ pipeline Spark + Kafka + dashboard | Báo cáo Hình kiến trúc |
| 6 | Định nghĩa nhãn | Endemic channel, onset, chống rò rỉ (timeline) | Báo cáo §3 |
| 7 | Đặc trưng & ghép khí hậu | KNN–IDW trạm → tỉnh; đặc trưng trễ 0–3 tháng | Báo cáo §3 |
| 8 | Mô hình | B0–B2, M1, T0–T2 | Spec §6 |
| 9 | Kết quả RQ1 | PR-AUC theo tầm (B0–B2, M1, T1, T2) & bản đồ nguy cơ | `tab_main`, `fig_vn_map` |
| 10 | Kết quả theo sự kiện | Detection rate, lead time, cảnh báo sai, chi phí | `tab_event`, `fig_leadtime`, `fig_cost_curve` |
| 11 | Kết quả RQ2 | Chuyển giao: đường cong hiệu quả dữ liệu & 4 nước ĐNÁ | `tab_transfer`, `tab_seasia`, `fig_e3_curve` |
| 12 | Giải thích | SHAP: yếu tố khí hậu quan trọng & độ nhạy độ trễ $d$ | `fig_shap`, `tab_ablation` |
| 13 | Kết quả RQ3 | Speedup, Parquet, broadcast join, streaming latency | `tab_sys`, `tab_stream`, `fig_scaling` |
| 14 | Đối chiếu thực tế | Định vị T1/T2 với D-MOSS, E-DENGUE, WHO EWARS, Lowe & lợi thế Spark/Kafka | `tab_monthly_bench`, Báo cáo §4.6 |
| 15 | Demo | Video dashboard 60–90 giây | — |
| 16 | Kết luận & giới hạn | Trả lời 3 RQ; giới hạn dữ liệu VN; hướng phát triển | Báo cáo §5 |
| 17 | Hỏi đáp | — | — |
| 18–19 | Phụ lục Q&A 1–2 | Chi tiết Ablation E4 & Bảng kiểm toán E0 10 nước | `tab_ablation`, `tab_e0_coverage` |

**Kịch bản demo (video 3–5 phút):**
1. `docker compose up`.
2. Chạy producer replay VN 2007–2010.
3. Dashboard cập nhật bản đồ, có cảnh báo cho một tỉnh.
4. Mở panel lead time của sự kiện đó.
5. Mở panel thông lượng.
