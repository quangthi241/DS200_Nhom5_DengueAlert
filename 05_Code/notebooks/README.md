# Chạy DengueAlert trên Google Colab

Nhóm tự tạo notebook `DengueAlert_colab.ipynb` theo các ô dưới đây. Không commit output lớn vào Drive.

## Ô 1 — Môi trường
```python
!pip -q install pyspark==3.5.1 lightgbm rapidfuzz unidecode shap pyyaml pyarrow
import os
os.environ["DENGUE_DATA"] = "/content/data"
os.environ["PYTHONPATH"] = "/content/05_Code/src"
```

## Ô 2 — Mã nguồn
Chọn một trong hai cách:
- Mount Drive rồi `!cp -r "/content/drive/MyDrive/.../04_FinalProject/05_Code" /content/`.
- Tải zip thư mục `05_Code` lên rồi giải nén.

```python
%cd /content/05_Code
!python -m pytest -q          # trên Colab có Java nên test_spark_jobs cũng phải chạy
```

## Ô 3 — Dữ liệu
Colab có khoảng 100 GB đĩa tạm. GHCN đủ 32 năm (~40 GB) vẫn vừa, nhưng mất khi phiên kết thúc. Vì vậy chỉ giữ lại **Parquet đã lọc** (vài GB): sao chép `processed/` sang Drive sau bước 4.
```python
!python -m denguealert.ingest.download_opendengue
!python -m denguealert.ingest.download_ghcn --years 1993 2024
!python -m denguealert.ingest.download_boundaries --iso VNM KHM LAO MYS THA TWN MEX --level ADM1
!python -m denguealert.ingest.download_boundaries --iso BRA COL PER PHL --level ADM2
```

## Ô 4 — Pipeline batch
Chạy theo RUNBOOK mục 3–4, với `--master local[*]`.

## Ô 5 — Thí nghiệm
Chạy theo RUNBOOK mục 5. M2 GRU: chọn runtime GPU, `!pip install torch`, rồi `run_e2 --with-gru`.

## Ô 6 — Lưu kết quả
```python
!cp -r /content/data/outputs /content/data/models "/content/drive/MyDrive/dengue_outputs/"
```
`outputs/` và `models/` chỉ vài trăm MB. `make_report` nên chạy ở máy có thư mục `06_Report`: đặt `DENGUE_DATA` trỏ tới bản outputs đã sao chép.

## Không làm trên Colab
- **S5 streaming:** cần Kafka/Docker; chạy ở laptop có Docker.
- **S1–S4:** số worker trên Colab chỉ là số luồng của 1 máy (`local[N]`). Ghi rõ điều này trong báo cáo, hoặc đo trên cụm Docker (`--master spark://localhost:7077 --workers 2`).
