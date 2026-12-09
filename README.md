# DS200 Final Project — Nhóm 5: DengueAlert (đề tài N3)

**Đề tài:** Cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết từ dữ liệu khí hậu, với học chuyển giao liên quốc gia cho Việt Nam và Đông Nam Á.

Thành viên: Trần Trọng Tấn (25210334) · Lê Quang Thi (25210337) · Vỏ Cẩm Thu (25210342) · Nguyễn Quang Lâm (25210289)

## Bắt đầu từ đâu (đọc theo thứ tự)

1. `00_Admin/REGISTRATION_N3.md`: bản đăng ký dán vào sheet.
2. `04_Design/DESIGN_N3_DengueAlert.md`: **đặc tả thiết kế, nguồn sự thật duy nhất**.
3. `04_Design/TASKS.md`: phân công 10 tuần theo người, tiêu chí hoàn thành, checklist go/no-go tuần 1.
4. `05_Code/RUNBOOK.md`: lệnh chạy từng bước.
5. `06_Report/main.pdf`: báo cáo LaTeX (36 trang). Các ô `[--]` màu đỏ do `make_report --final` tự điền.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `00_Admin/` | Bản đăng ký N3; bản mô tả chi tiết đề tài (`N3_DengueClimate.md`) |
| `02_Papers/N3_dengue/` | 13 bài báo PDF + `README.md` danh mục 33 tài liệu, đánh dấu ưu tiên đọc |
| `03_Datasets/README.md` | Nguồn dữ liệu, link tải, giấy phép |
| `04_Design/` | Đặc tả thiết kế, phân công |
| `05_Code/` | Mã nguồn Python/Spark/Kafka, kiểm thử, Docker, RUNBOOK |
| `06_Report/` | Báo cáo LaTeX: `latexmk -xelatex main.tex`; `tables/`, `figures/` do code sinh |
| `07_Slides/` | Dàn ý 16 slide và kịch bản demo |

## Trạng thái khi bàn giao

- Pipeline pandas đã chạy end-to-end trên dữ liệu OpenDengue thật; kiểm thử: 25 passed, 1 skipped.
- **Spark jobs và Kafka streaming chưa từng được chạy** (máy chuẩn bị không có Java; test Spark bị skip). Việc đầu tiên của tuần 1: chạy trên Docker hoặc Colab.

## Quy tắc

- Dữ liệu (~40 GB) và môi trường Python **không** đặt trong Google Drive hay trong repo. Dùng biến môi trường `DENGUE_DATA`.
- Chỉ chọn cấu hình trên tập val; tập test mở **một lần** bằng `make_report --final` (tuần 8).
- Không gõ tay số vào báo cáo. Đổi phương pháp → sửa đặc tả trước (nhật ký quyết định §12), rồi mới sửa code/báo cáo.
