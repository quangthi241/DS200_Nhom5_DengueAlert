"""OpenDengue -> dengue_monthly.parquet bằng Spark (cùng quy tắc với ``normalize.py``).

Spark làm phần nặng (đọc 2,8 triệu dòng, lọc, tính tháng giữa kỳ, gộp trùng, gộp tuần -> tháng,
chọn ưu tiên); lấp lưới tháng + lọc đơn vị nguồn chạy theo unit bằng ``applyInPandas``.

CLI:  python -m denguealert.jobs.dengue_normalize --master local[4] [--countries ...]
"""
from __future__ import annotations

import pandas as pd

from ..config import path
from ..normalize import MIN_WEEKS_PER_MONTH, OUT_COLS, complete_grid, filter_units
from .common import log_sys, setup, timer


def extra(ap):
    ap.add_argument("--countries", nargs="*")


def main():
    a, cfg, spark, workers = setup(__doc__, "dengue_normalize", extra)
    from pyspark.sql import Window, functions as F

    c = cfg["countries"]
    countries = a.countries or (c["target_main"] + c["target_aux"] + sorted(set().union(*c["source_groups"].values())))
    csv = str(path(cfg, "raw", "opendengue", cfg["sources"]["opendengue_csv"]))
    with timer() as t:
        d = spark.read.csv(csv, header=True, nullValue="NA", inferSchema=False)
        d = d.filter(F.col("S_res").isin("Admin1", "Admin2") & F.col("T_res").isin("Week", "Month")
                     & F.col("ISO_A0").isin(countries))
        st, en = F.to_date("calendar_start_date"), F.to_date("calendar_end_date")
        mid_month = F.date_add(st, (F.datediff(en, st) / 2).cast("int"))
        d = (d.withColumn("mid", F.when(F.col("T_res") == "Week", F.date_add(st, 3)).otherwise(mid_month))
              .withColumn("month", F.trunc("mid", "month"))
              .withColumn("unit_id", F.concat_ws("|", "ISO_A0", "full_name"))
              .withColumn("adm_name", F.when(F.col("S_res") == "Admin2", F.col("adm_2_name"))
                          .otherwise(F.col("adm_1_name")))
              .withColumn("cases", F.col("dengue_total").cast("double"))
              .filter(F.col("cases").isNotNull()))
        meta = d.groupBy("unit_id").agg(F.first("ISO_A0").alias("country"), F.first("adm_name").alias("adm_name"),
                                        F.first("S_res").alias("s_res"))
        wk = (d.filter(F.col("T_res") == "Week")
               .groupBy("unit_id", "calendar_start_date").agg(F.max("cases").alias("cases"), F.first("month").alias("month"))
               .groupBy("unit_id", "month").agg(F.sum("cases").alias("cases"), F.count("*").alias("n_weeks"))
               .filter(F.col("n_weeks") >= MIN_WEEKS_PER_MONTH).select("unit_id", "month", "cases", F.lit(0).alias("prio")))
        mo = (d.filter(F.col("T_res") == "Month").groupBy("unit_id", "month").agg(F.max("cases").alias("cases"))
               .withColumn("prio", F.lit(1)))
        w = Window.partitionBy("unit_id", "month").orderBy("prio")
        m = (wk.unionByName(mo).withColumn("r", F.row_number().over(w)).filter("r = 1").drop("r", "prio")
               .join(meta, "unit_id")
               .withColumn("month", F.col("month").cast("timestamp"))
               .withColumn("year", F.year("month")).withColumn("cal_month", F.month("month"))
               .select(*OUT_COLS))
        schema = m.schema
        grid = m.groupBy("unit_id").applyInPandas(lambda g: complete_grid(g)[OUT_COLS], schema=schema).toPandas()
        sources = set().union(*c["source_groups"].values()) - set(c["target_main"]) - set(c["target_aux"])
        u = cfg["units"]
        grid = filter_units(grid, sources, u["min_mean_cases"], u["min_months"], u["max_units_per_country"])
        grid["month"] = pd.to_datetime(grid["month"])
        out = path(cfg, "processed", "dengue_monthly.parquet", mkdir=True)
        grid.to_parquet(out, index=False)
    log_sys(cfg, "s4", "S4", a.tag or "dengue_normalize", workers, t["seconds"])
    print(f"[dengue_normalize] {grid['unit_id'].nunique()} đơn vị, {len(grid)} unit-tháng -> {out}")
    spark.stop()


if __name__ == "__main__":
    main()
