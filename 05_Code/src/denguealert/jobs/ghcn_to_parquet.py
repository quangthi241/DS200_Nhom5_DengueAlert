"""S1 — GHCN-Daily by_year CSV -> Parquet phân vùng (year, country).

Giữ TMAX/TMIN/TAVG/PRCP, bỏ quan trắc có Q_FLAG (lỗi kiểm định chất lượng), đổi đơn vị
(phần mười °C / mm -> °C / mm). ``--countries`` (ISO3) lọc theo tiền tố FIPS của mã trạm;
bỏ trống = toàn cầu (dùng cho benchmark S1 đầy đủ).

CLI:  python -m denguealert.jobs.ghcn_to_parquet --master local[4] --years 1993 2024 [--countries VNM BRA ...]
"""
from __future__ import annotations

from ..config import path
from .common import ISO_TO_FIPS, log_sys, setup, timer


def extra(ap):
    ap.add_argument("--years", nargs=2, type=int)
    ap.add_argument("--countries", nargs="*")
    ap.add_argument("--out", default="ghcn_parquet", help="tên thư mục đầu ra trong processed/")


def main():
    a, cfg, spark, workers = setup(__doc__, "ghcn_to_parquet", extra)
    from pyspark.sql import functions as F, types as T

    y0, y1 = a.years or cfg["sources"]["ghcn_years"]
    files = [str(path(cfg, "raw", "ghcn", "by_year", f"{y}.csv")) for y in range(y0, y1 + 1)]
    files = [f for f in files if __import__("os").path.exists(f)]
    if not files:
        raise SystemExit("Không thấy file GHCN by_year nào. Chạy ingest.download_ghcn trước.")
    schema = T.StructType([T.StructField(c, T.StringType()) for c in
                           ["ID", "DATE", "ELEMENT", "DATA_VALUE", "M_FLAG", "Q_FLAG", "S_FLAG", "OBS_TIME"]])
    elements = cfg["climate"]["elements"]
    out = str(path(cfg, "processed", a.out, mkdir=True))
    with timer() as t:
        df = spark.read.csv(files, header=True, schema=schema)
        df = df.filter(F.col("ELEMENT").isin(elements) & F.col("Q_FLAG").isNull())
        df = df.withColumn("country", F.substring("ID", 1, 2))
        if a.countries:
            df = df.filter(F.col("country").isin([ISO_TO_FIPS[c] for c in a.countries]))
        df = (df.select(F.col("ID").alias("station_id"),
                        F.to_date("DATE", "yyyyMMdd").alias("date"),
                        F.col("ELEMENT").alias("element"),
                        (F.col("DATA_VALUE").cast("double") / 10.0).alias("value"),
                        "country")
                .withColumn("year", F.year("date")))
        (df.repartition("year", "country").write.mode("overwrite")
           .partitionBy("year", "country").parquet(out))
    n_files = len(files)
    raw_gb = sum(__import__("os").path.getsize(f) for f in files) / 1e9
    log_sys(cfg, "s1", "S1", a.tag or f"csv->parquet {n_files} năm", workers, t["seconds"], raw_gb=round(raw_gb, 2))
    spark.stop()


if __name__ == "__main__":
    main()
