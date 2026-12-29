# Dữ liệu — đề tài N3 DengueAlert

Dữ liệu **không** lưu trong thư mục này (Google Drive) vì quá lớn. Mã nguồn tải dữ liệu về thư mục chỉ định bởi `DENGUE_DATA` (mặc định `~/dengue_data`). Xem `../05_Code/RUNBOOK.md`.

| Mã | Nguồn | Kích thước | Giấy phép | Link | Đã kiểm tra |
|---|---|---|---|---|---|
| D1 | OpenDengue V1.3.1, Temporal extract | zip 55,2 MB → CSV 504 MB, 2.834.996 dòng, 128 nước | CC BY 4.0 | https://raw.githubusercontent.com/OpenDengue/master-repo/main/data/releases/V1.3.1/Temporal_extract_V1_3_1.zip | 2026-11-30, tải và đếm |
| D1b | OpenDengue V1.3.1, Spatial extract | zip 55,0 MB → CSV 503 MB | CC BY 4.0 | cùng thư mục release | 2026-11-30 |
| D2 | NOAA GHCN-Daily `csv/by_year/` | ~1,3 GB/năm (2000: 1.258,8 MB; 2004: 1.334,8 MB) | CC0 | https://noaa-ghcn-pds.s3.amazonaws.com/csv/by_year/2005.csv | 2026-11-29 (Claude Science) |
| D3 | `ghcnd-stations.txt`, `ghcnd-inventory.txt` | 11 MB, 35 MB. VN: 56 trạm; 16 trạm còn đo TMAX đến ≥2024 | CC0 | https://noaa-ghcn-pds.s3.amazonaws.com/ghcnd-stations.txt | 2026-11-30 |
| D4 | NASA POWER daily point API (T2M, RH2M, PRECTOTCORR…) | 1 request/đơn vị, từ 1981 | Miễn phí, không key | https://power.larc.nasa.gov/api/temporal/daily/point | 2026-11-30, gọi thử Hà Nội 1995 |
| D5 | geoBoundaries gbOpen | VNM ADM1: 64 đơn vị | Public domain | https://www.geoboundaries.org/api/current/gbOpen/VNM/ADM1/ | 2026-11-30 |

Độ phủ chi tiết theo nước: `../04_Design/DESIGN_N3_DengueAlert.md` §3.

*Tài liệu khảo sát các đề tài ứng viên ban đầu không đính kèm trong repo nộp; đặc tả chính thức của đề tài N3 nằm ở `../04_Design/DESIGN_N3_DengueAlert.md`.*
