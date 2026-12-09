"""S4 — dựng nhãn + feature store bằng Spark (applyInPandas theo unit), cùng code với bản pandas.

  dengue_monthly (+ unit_climate_monthly + units) -> groupBy(unit_id).applyInPandas(
      compute_labels -> build_unit_features) -> processed/features/ (Parquet, partitionBy country, horizon)
Đồng thời ghi processed/labels.parquet nếu --write-labels.

CLI:  python -m denguealert.jobs.build_features --master local[4] [--delay 1] [--write-labels]
"""
from __future__ import annotations

import pandas as pd

from ..climate import CLIMATE_VARS
from ..config import path
from ..features import build_unit_features, climate_climatology
from ..labels import compute_labels
from .common import log_sys, setup, timer


def extra(ap):
    ap.add_argument("--delay", type=int)
    ap.add_argument("--write-labels", action="store_true")
    ap.add_argument("--out", default="features")


def main():
    a, cfg, spark, workers = setup(__doc__, "build_features", extra)
    from pyspark.sql import functions as F

    lp, fc = cfg["labels"], cfg["forecast"]
    delay = fc["delay"] if a.delay is None else a.delay
    m = pd.read_parquet(path(cfg, "processed", "dengue_monthly.parquet"))
    cp = path(cfg, "processed", "unit_climate_monthly.parquet")
    clim = pd.read_parquet(cp) if cp.exists() else None
    up = path(cfg, "processed", "units.parquet")
    vars_: list[str] = []
    if clim is not None:
        vars_ = [v for v in CLIMATE_VARS if v in clim and clim[v].notna().any()]
        m = m.merge(clim[["unit_id", "month"] + vars_ + ["n_stations", "climate_coverage"]],
                    on=["unit_id", "month"], how="left")
        m = m.merge(climate_climatology(clim, tuple(cfg["splits"]["target"]["train"])),
                    on=["unit_id", "cal_month"], how="left")
    if up.exists():
        m = m.merge(pd.read_parquet(up)[["unit_id", "lat"]], on="unit_id", how="left")

    def per_unit(g: pd.DataFrame) -> pd.DataFrame:
        g = g.copy()
        g["month"] = pd.to_datetime(g["month"])
        lab = compute_labels(g, K=lp["K"], k_sigma=lp["k_sigma"], min_history=lp["min_history"],
                             min_cases=lp["min_cases"])
        f = build_unit_features(lab, delay, fc["horizons"], fc["climate_lags"], vars_)
        return f[f["y"].notna()]

    sample = per_unit(m[m["unit_id"] == m["unit_id"].iloc[0]])
    schema = spark.createDataFrame(sample.head(1) if len(sample) else sample).schema
    with timer() as t:
        sdf = spark.createDataFrame(m).repartition(cfg["spark"]["shuffle_partitions"], "unit_id")
        feats = sdf.groupBy("unit_id").applyInPandas(per_unit, schema=schema)
        out = str(path(cfg, "processed", a.out))
        feats.write.mode("overwrite").partitionBy("country", "horizon").parquet(out)
        n = spark.read.parquet(out).count()
    log_sys(cfg, "s4", "S4", a.tag or f"build_features delay={delay}", workers, t["seconds"], rows=n)
    if a.write_labels:
        lab = compute_labels(pd.read_parquet(path(cfg, "processed", "dengue_monthly.parquet")),
                             K=lp["K"], k_sigma=lp["k_sigma"], min_history=lp["min_history"], min_cases=lp["min_cases"])
        lab.to_parquet(path(cfg, "processed", "labels.parquet"), index=False)
    print(f"[build_features] {n} dòng -> {out}")
    spark.stop()


if __name__ == "__main__":
    main()
