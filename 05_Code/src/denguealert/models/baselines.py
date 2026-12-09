"""Baseline B0 (climatology), B1 (persistence), B2 (logistic regression) — spec §6.

B2 mặc định dùng scikit-learn (nhanh, đủ cho VN). Bản Spark MLlib tương đương nằm ở
``fit_predict_logreg_spark`` để minh hoạ MLlib trong báo cáo (cùng chuẩn hoá + L2).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..features import feature_columns


def predict_b0(train: pd.DataFrame, rows: pd.DataFrame) -> np.ndarray:
    """P = tần suất vượt ngưỡng cùng tháng lịch (của tháng đích) của đơn vị trong train.
    Dự phòng: tần suất của đơn vị -> tần suất toàn bộ train."""
    tm = lambda d: pd.to_datetime(d["target_month"]).dt.month
    tr = train.assign(tm=tm(train))
    by_um = tr.groupby(["unit_id", "tm"])["y"].mean()
    by_u = tr.groupby("unit_id")["y"].mean()
    glob = float(tr["y"].mean()) if len(tr) else 0.0
    r = rows.assign(tm=tm(rows))
    p = pd.Series(by_um.reindex(pd.MultiIndex.from_frame(r[["unit_id", "tm"]])).to_numpy(), index=r.index)
    p = p.fillna(r["unit_id"].map(by_u)).fillna(glob)
    return p.to_numpy(dtype=float)


def predict_b1(rows: pd.DataFrame, delay: int) -> np.ndarray:
    """P = trạng thái vượt ngưỡng gần nhất đã biết (exceed_lag{delay}); thiếu -> 0."""
    return rows[f"exceed_lag{delay}"].fillna(0).to_numpy(dtype=float)


def fit_predict_b2(train: pd.DataFrame, rows_list: list[pd.DataFrame], seed: int = 0,
                   C: float = 1.0) -> list[np.ndarray]:
    cols = feature_columns(train)
    cols = [c for c in cols if train[c].notna().any()]
    model = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                          LogisticRegression(C=C, max_iter=2000, random_state=seed))
    model.fit(train[cols], train["y"].astype(int))
    return [model.predict_proba(r[cols])[:, 1] for r in rows_list]


def fit_predict_logreg_spark(spark, train: pd.DataFrame, rows: pd.DataFrame, reg: float = 0.01):
    """Spark MLlib: Imputer -> VectorAssembler -> StandardScaler -> LogisticRegression (L2)."""
    from pyspark.ml import Pipeline
    from pyspark.ml.classification import LogisticRegression as SLR
    from pyspark.ml.feature import Imputer, StandardScaler as SScaler, VectorAssembler
    from pyspark.ml.functions import vector_to_array

    cols = [c for c in feature_columns(train) if train[c].notna().any()]
    imp_cols = [c + "_imp" for c in cols]
    to_sdf = lambda d: spark.createDataFrame(d[cols + ["y"]].astype(float))
    pipe = Pipeline(stages=[
        Imputer(inputCols=cols, outputCols=imp_cols, strategy="median"),
        VectorAssembler(inputCols=imp_cols, outputCol="raw", handleInvalid="keep"),
        SScaler(inputCol="raw", outputCol="features", withMean=True, withStd=True),
        SLR(featuresCol="features", labelCol="y", regParam=reg, elasticNetParam=0.0),
    ])
    m = pipe.fit(to_sdf(train))
    out = m.transform(to_sdf(rows)).select(vector_to_array("probability")[1].alias("p")).toPandas()
    return out["p"].to_numpy()
