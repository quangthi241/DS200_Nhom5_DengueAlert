"""Kiểm thử Spark nhỏ end-to-end. Tự BỎ QUA khi không có pyspark hoặc Java (máy local không có JDK).
Chạy được trên Colab (có sẵn Java) hoặc trong container Spark của docker-compose."""
import shutil

import numpy as np
import pandas as pd
import pytest

pyspark = pytest.importorskip("pyspark")
if shutil.which("java") is None:
    pytest.skip("không có Java", allow_module_level=True)
try:
    import subprocess
    subprocess.run(["java", "-version"], check=True, capture_output=True)
except Exception:
    pytest.skip("Java không chạy được", allow_module_level=True)

from conftest import make_climate, make_monthly
from denguealert.features import build_features, build_unit_features, climate_climatology
from denguealert.labels import compute_labels


@pytest.fixture(scope="module")
def spark():
    from pyspark.sql import SparkSession
    s = SparkSession.builder.master("local[2]").appName("test").config("spark.sql.shuffle.partitions", 4).getOrCreate()
    yield s
    s.stop()


def test_apply_in_pandas_features_match_pandas(spark):
    m = make_monthly(n_units=3, years=(1995, 2009))
    c = make_climate(m)
    vars_ = ["tmean", "tmax", "tmin", "prcp_sum", "rain_days", "max_dry_spell", "rh_mean"]
    mm = m.merge(c, on=["unit_id", "month"]).merge(climate_climatology(c, (1997, 2004)), on=["unit_id", "cal_month"])

    def per_unit(g):
        g = g.copy(); g["month"] = pd.to_datetime(g["month"])
        f = build_unit_features(compute_labels(g), 1, [1, 2, 3], [0, 1, 2, 3], vars_)
        return f[f["y"].notna()]

    sample = per_unit(mm[mm["unit_id"] == "VNM|U0"])
    schema = spark.createDataFrame(sample.head(1)).schema
    got = spark.createDataFrame(mm).groupBy("unit_id").applyInPandas(per_unit, schema=schema).toPandas()
    exp = build_features(compute_labels(m), c, 1, [1, 2, 3], [0, 1, 2, 3], (1997, 2004))
    key = ["unit_id", "origin", "horizon"]
    got["origin"] = pd.to_datetime(got["origin"])
    j = exp.merge(got, on=key, suffixes=("", "_s"))
    assert len(j) == len(exp)
    assert np.allclose(j["tmean_anom_lag2"], j["tmean_anom_lag2_s"], equal_nan=True)
    assert np.allclose(j["y"], j["y_s"])


def test_haversine_join(spark):
    from pyspark.sql import functions as F
    from denguealert.jobs.station_unit_join import haversine
    df = spark.createDataFrame([(21.0, 105.8, 21.5, 105.8)], ["a", "b", "c", "d"])
    v = df.select(haversine(F, F.col("a"), F.col("b"), F.col("c"), F.col("d")).alias("km")).first()["km"]
    assert abs(v - 55.6) < 0.5
