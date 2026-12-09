"""S3 — ghép không gian trạm GHCN -> đơn vị (spec §4.5 bước 2), so sánh broadcast vs shuffle.

Cách ghép: chia lưới 2° (≈ 220 km > bán kính 150 km). Mỗi đơn vị được "nổ" ra 9 ô lân cận,
equi-join theo ô với trạm, rồi lọc haversine <= radius và giữ tối đa 10 trạm gần nhất / đơn vị.
  --join broadcast : F.broadcast(units)  -> BroadcastHashJoin
  --join shuffle   : tắt auto-broadcast   -> SortMergeJoin (shuffle cả hai phía)
Đầu ra: processed/unit_station_map.parquet [unit_id, station_id, dist_km, rank]

CLI:  python -m denguealert.jobs.station_unit_join --master local[4] --join broadcast
"""
from __future__ import annotations

from ..config import path
from .common import log_sys, setup, timer
from .stations import read_stations

CELL_DEG = 2.0
MAX_CANDIDATES = 10


def extra(ap):
    ap.add_argument("--join", choices=["broadcast", "shuffle"], default="broadcast")
    ap.add_argument("--all-stations", action="store_true", help="dùng toàn bộ ~125k trạm (benchmark)")


def haversine(F, lat1, lon1, lat2, lon2):
    r = F.radians
    a = (F.sin((r(lat2) - r(lat1)) / 2) ** 2
         + F.cos(r(lat1)) * F.cos(r(lat2)) * F.sin((r(lon2) - r(lon1)) / 2) ** 2)
    return F.lit(2 * 6371.0) * F.asin(F.sqrt(a))


def main():
    a, cfg, spark, workers = setup(__doc__, "station_unit_join", extra)
    from pyspark.sql import Window, functions as F

    radius = float(cfg["climate"]["radius_km"])
    st_pd = read_stations(path(cfg, "raw", "ghcn", "ghcnd-stations.txt"))
    units_pd = __import__("pandas").read_parquet(path(cfg, "processed", "units.parquet")).dropna(subset=["lat"])
    if a.join == "shuffle":
        spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
    with timer() as t:
        st = spark.createDataFrame(st_pd[["station_id", "lat", "lon"]]).select(
            "station_id", F.col("lat").alias("s_lat"), F.col("lon").alias("s_lon"),
            F.floor(F.col("lat") / CELL_DEG).alias("cy"), F.floor(F.col("lon") / CELL_DEG).alias("cx"))
        off = spark.createDataFrame([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)], ["di", "dj"])
        un = (spark.createDataFrame(units_pd[["unit_id", "lat", "lon"]])
                .crossJoin(F.broadcast(off))
                .select("unit_id", "lat", "lon",
                        (F.floor(F.col("lat") / CELL_DEG) + F.col("di")).alias("cy"),
                        (F.floor(F.col("lon") / CELL_DEG) + F.col("dj")).alias("cx")))
        left = F.broadcast(un) if a.join == "broadcast" else un
        j = (left.join(st, ["cy", "cx"])
                 .withColumn("dist_km", haversine(F, F.col("lat"), F.col("lon"), F.col("s_lat"), F.col("s_lon")))
                 .filter(F.col("dist_km") <= radius))
        w = Window.partitionBy("unit_id").orderBy("dist_km")
        res = (j.withColumn("rank", F.row_number().over(w) - 1).filter(F.col("rank") < MAX_CANDIDATES)
                .select("unit_id", "station_id", "dist_km", "rank"))
        out = str(path(cfg, "processed", "unit_station_map.parquet"))
        res.write.mode("overwrite").parquet(out)
        n = spark.read.parquet(out).count()
    log_sys(cfg, "s3", "S3", a.tag or f"join {a.join}", workers, t["seconds"], pairs=n)
    spark.stop()


if __name__ == "__main__":
    main()
