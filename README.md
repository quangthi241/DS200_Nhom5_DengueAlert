# DS200 Final Project — Nhóm 5: DengueAlert (đề tài N3)

**Đề tài:** Cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết từ dữ liệu khí hậu, với học chuyển giao liên quốc gia cho Việt Nam và Đông Nam Á.

Thành viên: Trần Trọng Tấn (25210334) · Lê Quang Thi (25210337) · Vỏ Cẩm Thu (25210342) · Nguyễn Quang Lâm (25210289)

## Bắt đầu từ đâu (đọc theo thứ tự)

1. `00_Admin/REGISTRATION_N3.md`: bản đăng ký dán vào sheet.
2. `04_Design/DESIGN_N3_DengueAlert.md`: **đặc tả thiết kế, nguồn sự thật duy nhất**.
3. `04_Design/TASKS.md`: phân công 10 tuần theo người, tiêu chí hoàn thành, checklist go/no-go tuần 1.
4. `05_Code/RUNBOOK.md`: lệnh chạy từng bước.
5. `06_Report/main.tex`: nguồn LaTeX báo cáo (biên dịch lại `main.pdf` bằng `latexmk -xelatex main.tex` sau khi cập nhật bảng/chương).

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `00_Admin/` | Bản đăng ký N3; bản mô tả chi tiết đề tài (`N3_DengueClimate.md`) |
| `02_Papers/N3_dengue/` | 13 bài báo PDF + `README.md` danh mục 37 tài liệu, đánh dấu ưu tiên đọc |
| `03_Datasets/README.md` | Nguồn dữ liệu, link tải, giấy phép |
| `04_Design/` | Đặc tả thiết kế, phân công |
| `05_Code/` | Mã nguồn Python/Spark/Kafka, kiểm thử, Docker, RUNBOOK |
| `06_Report/` | Báo cáo LaTeX (`latexmk -xelatex main.tex`); `tables/`, `figures/` do `make_report.py` sinh |
| `07_Slides/` | Script dựng slide (`build_slides.py`), `OUTLINE.md`, `DengueAlert_Nhom5.pptx` (17 slide chính + 2 phụ lục Q&A) |

## Trạng thái hoàn thiện

- Đã hoàn tất toàn bộ thực nghiệm mô hình (`E0`–`E4`), hiệu năng hệ thống Spark batch & Kafka streaming (`S1`–`S5`) và tổng hợp số liệu tập test (`make_report --final`).
- Đã bổ sung đối chiếu định lượng & hạ tầng với các hệ thống cảnh báo thực tế (D-MOSS, E-DENGUE, WHO-TDR EWARS, Lowe et al.) trong `06_Report/chapters/04b_ket_qua.tex` (`tab_monthly_bench.tex`, `tab_ext_bench`) và Slide 14 của `07_Slides/DengueAlert_Nhom5.pptx`.
- **Lưu ý biên dịch PDF:** `06_Report/main.pdf` cần được biên dịch lại trên máy có TeX Live (`cd 06_Report && latexmk -xelatex main.tex`) hoặc Overleaf để đồng bộ với các cập nhật mới nhất trong `chapters/` và `tables/`.

## Quy tắc

- Dữ liệu (~40 GB) và môi trường Python **không** đặt trong Google Drive hay trong repo. Dùng biến môi trường `DENGUE_DATA`.
- Chỉ chọn cấu hình trên tập val; tập test mở **một lần** bằng `make_report --final` (tuần 8).
- Không gõ tay số vào báo cáo. Đổi phương pháp → sửa đặc tả trước (nhật ký quyết định §12), rồi mới sửa code/báo cáo.
