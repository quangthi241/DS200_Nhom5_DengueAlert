"""Khí hậu tháng theo đơn vị từ ghcn_parquet + unit_station_map (spec §4.5), bản Spark.

Cùng công thức với ``denguealert.climate`` (pandas, có kiểm thử):
  1. ngày/trạm: pivot TMAX/TMIN/TAVG/PRCP; tmean = TAVG, thiếu thì (TMAX+TMIN)/2
  2. tháng/trạm: tmean/tmax/tmin TB, prcp_sum, rain_days (>=1 mm), max_dry_spell (gaps-and-islands),
     coverage = số ngày có số liệu / số ngày của tháng
  3. tháng/đơn vị: k = 3 trạm gần nhất có coverage >= 0,5; IDW w = 1/max(d, 1 km)^2
Đầu ra: processed/unit_climate_monthly_ghcn.parquet

CLI:  python -m denguealert.jobs.climate_monthly --master local[4] [--join broadcast|shuffle]
"""
from __future__ import annotations

from ..climate import MIN_STATION_COVERAGE
from ..config import path
from .common import log_sys, setup, timer


def extra(ap):
    ap.add_argument("--join", choices=["broadcast", "shuffle"], default="broadcast")


def main():
    a, cfg, spark, workers = setup(__doc__, "climate_monthly", extra)
    from pyspark.sql import Window, functions as F

    k, rain = int(cfg["climate"]["knn_k"]), float(cfg["climate"]["rain_day_mm"])
    if a.join == "shuffle":
        spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
    with timer() as t:
        smap = spark.read.parquet(str(path(cfg, "processed", "unit_station_map.parquet")))
        stations = smap.select("station_id").distinct()
        g = spark.read.parquet(str(path(cfg, "processed", "ghcn_parquet")))
        g = g.join(F.broadcast(stations) if a.join == "broadcast" else stations, "station_id")
        daily = (g.groupBy("station_id", "date").pivot("element", ["TMAX", "TMIN", "TAVG", "PRCP"]).agg(F.first("value"))
                  .withColumn("tmean_d", F.coalesce(F.col("TAVG"), (F.col("TMAX") + F.col("TMIN")) / 2))
                  .withColumn("month", F.trunc("date", "month"))
                  .withColumn("dry", (F.col("PRCP") < rain).cast("int")))
        # chuỗi ngày khô dài nhất trong tháng: đánh số đảo bằng hiệu row_number
        w_all = Window.partitionBy("station_id", "month").orderBy("date")
        w_dry = Window.partitionBy("station_id", "month", "dry").orderBy("date")
        p = daily.filter(F.col("PRCP").isNotNull()).withColumn(
            "grp", F.row_number().over(w_all) - F.row_number().over(w_dry))
        spell = (p.filter("dry = 1").groupBy("station_id", "month", "grp").count()
                  .groupBy("station_id", "month").agg(F.max("count").cast("double").alias("max_dry_spell")))
        sm = (daily.groupBy("station_id", "month").agg(
                F.avg("tmean_d").alias("tmean"), F.avg("TMAX").alias("tmax"), F.avg("TMIN").alias("tmin"),
                F.sum("PRCP").alias("prcp_sum"),
                F.sum((F.col("PRCP") >= rain).cast("double")).alias("rain_days"),
                F.count(F.when(F.col("PRCP").isNotNull(), 1)).alias("n_prcp"),
                F.countDistinct("date").alias("n_days"))
              .join(spell, ["station_id", "month"], "left")
              .withColumn("max_dry_spell", F.when(F.col("n_prcp") > 0, F.coalesce("max_dry_spell", F.lit(0.0))))
              .withColumn("rain_days", F.when(F.col("n_prcp") > 0, F.col("rain_days")))
              .withColumn("prcp_sum", F.when(F.col("n_prcp") > 0, F.col("prcp_sum")))
              .withColumn("coverage", F.col("n_days") / F.dayofmonth(F.last_day("month")))
              .filter(F.col("coverage") >= MIN_STATION_COVERAGE))
        j = smap.join(sm, "station_id")
        wk = Window.partitionBy("unit_id", "month").orderBy("dist_km")
        j = (j.withColumn("r", F.row_number().over(wk)).filter(F.col("r") <= k)
              .withColumn("w", 1.0 / F.pow(F.greatest(F.col("dist_km"), F.lit(1.0)), 2)))
        vars_ = ["tmean", "tmax", "tmin", "prcp_sum", "rain_days", "max_dry_spell"]
        aggs = [(F.sum(F.col(v) * F.col("w")) / F.sum(F.when(F.col(v).isNotNull(), F.col("w")))).alias(v) for v in vars_]
        res = (j.groupBy("unit_id", "month").agg(*aggs, F.count("*").cast("double").alias("n_stations"),
                                                 F.avg("coverage").alias("climate_coverage"))
                .withColumn("month", F.col("month").cast("timestamp"))
                .withColumn("climate_source", F.lit("ghcn")))
        out = path(cfg, "processed", "unit_climate_monthly_ghcn.parquet")
        res.toPandas().to_parquet(out, index=False)
    log_sys(cfg, "s3", "S3", a.tag or f"climate join {a.join}", workers, t["seconds"])
    print(f"[climate_monthly] -> {out}")
    spark.stop()


if __name__ == "__main__":
    main()
