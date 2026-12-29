"""S2 — truy vấn 1 nước × 1 thập kỷ: CSV thô vs Parquet (lọc sau đọc) vs Parquet + partition pruning.

Truy vấn: trung bình TMAX theo tháng cho các trạm của một nước trong 10 năm.
CLI:  python -m denguealert.jobs.bench_query --master local[4] --country VNM --years 2001 2010 [--repeat 3]
"""
from __future__ import annotations

from ..config import path
from .common import ISO_TO_FIPS, log_sys, setup, timer


def extra(ap):
    ap.add_argument("--country", default="VNM")
    ap.add_argument("--years", nargs=2, type=int, default=[2001, 2010])
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--parquet", default="ghcn_parquet", help="tên thư mục Parquet trong processed/")


def main():
    a, cfg, spark, workers = setup(__doc__, "bench_query", extra)
    from pyspark.sql import functions as F

    fips, (y0, y1) = ISO_TO_FIPS[a.country], a.years
    csvs = [str(path(cfg, "raw", "ghcn", "by_year", f"{y}.csv")) for y in range(y0, y1 + 1)]
    pq = str(path(cfg, "processed", a.parquet))

    def q_csv():
        d = spark.read.csv(csvs, header=True)
        d = d.filter((F.substring("ID", 1, 2) == fips) & (F.col("ELEMENT") == "TMAX"))
        return d.groupBy(F.substring("DATE", 1, 6)).agg(F.avg(F.col("DATA_VALUE").cast("double"))).count()

    def q_parquet_nopruning():
        # đọc toàn bộ cột/phân vùng rồi mới lọc theo cột thường (tắt pushdown để làm mốc so sánh)
        spark.conf.set("spark.sql.parquet.filterPushdown", "false")
        d = spark.read.parquet(pq).withColumn("c2", F.substring("station_id", 1, 2))
        d = d.filter((F.col("c2") == fips) & (F.year("date").between(y0, y1)) & (F.col("element") == "TMAX"))
        n = d.groupBy(F.date_format("date", "yyyyMM")).agg(F.avg("value")).count()
        spark.conf.set("spark.sql.parquet.filterPushdown", "true")
        return n

    def q_parquet_pruned():
        d = spark.read.parquet(pq).filter((F.col("country") == fips) & F.col("year").between(y0, y1)
                                          & (F.col("element") == "TMAX"))
        return d.groupBy(F.date_format("date", "yyyyMM")).agg(F.avg("value")).count()

    for name, fn in [("csv", q_csv), ("parquet", q_parquet_nopruning), ("parquet+pruning", q_parquet_pruned)]:
        for r in range(a.repeat):
            with timer() as t:
                fn()
            log_sys(cfg, "s2", "S2", f"{name} {a.country} {y0}-{y1}", workers, t["seconds"], run=r)
    spark.stop()


if __name__ == "__main__":
    main()
