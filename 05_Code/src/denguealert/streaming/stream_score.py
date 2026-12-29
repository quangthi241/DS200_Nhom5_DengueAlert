"""S5 — Spark Structured Streaming: Kafka -> trạng thái theo đơn vị (applyInPandasWithState) -> chấm điểm
mô hình T1 đã lưu -> cảnh báo (Kafka topic dengue.alerts + Parquet outputs/stream/alerts).

Cần package Kafka cho Spark (tự thêm qua spark.jars.packages):
  python -m denguealert.streaming.stream_score --master local[4] --source b --run-tag 500 [--trigger 2]
Dừng bằng Ctrl+C (checkpoint lưu ở outputs/stream/checkpoint_<tag>; xoá để chạy lại từ đầu).
"""
from __future__ import annotations

import argparse
import json
import time

import pandas as pd

from ..config import load_config, path
from ..features import climate_climatology
from .state_logic import features_for, load_state, merge, ready_origins

def _kafka_pkg() -> str:
    try:
        import pyspark
        ver = pyspark.__version__
    except Exception:
        ver = "3.5.1"
    return f"org.apache.spark:spark-sql-kafka-0-10_2.12:{ver}"


KAFKA_PKG = _kafka_pkg()
_MODELS: dict = {}


def _models(mdir: str, source: str, horizons):
    if not _MODELS:
        import lightgbm as lgb
        from pathlib import Path
        p = Path(mdir)
        cp = p / f"cols_T1_{source}.json"
        if not cp.exists():
            cp = p / "cols.json"
        _MODELS["cols"] = json.loads(cp.read_text())
        tf = p / f"taus_T1_{source}.json"
        _MODELS["taus"] = {int(k): v for k, v in json.loads(tf.read_text()).items()} if tf.exists() else {}
        for h in horizons:
            _MODELS[h] = lgb.Booster(model_file=str(p / f"T1_{source}_h{h}.txt"))
    return _MODELS


def _ensure_topics(bootstrap: str, topics: list[str], num_partitions: int = 8) -> None:
    from kafka.admin import KafkaAdminClient, NewTopic
    from kafka.errors import TopicAlreadyExistsError
    adm = KafkaAdminClient(bootstrap_servers=bootstrap)
    try:
        existing = set(adm.list_topics())
        missing = [NewTopic(t, num_partitions=num_partitions, replication_factor=1)
                   for t in topics if t not in existing]
        if missing:
            try:
                adm.create_topics(missing)
            except TopicAlreadyExistsError:
                pass
    finally:
        adm.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--master")
    ap.add_argument("--source", default="c", help="nhóm nguồn của mô hình T1 đã lưu bởi E3")
    ap.add_argument("--run-tag", default="default", help="nhãn lần chạy (vd. tốc độ msg/s) cho bench S5")
    ap.add_argument("--topic-suffix", default="", help="trùng với producer --topic-suffix")
    ap.add_argument("--trigger", type=float, default=2.0, help="giây giữa các micro-batch")
    a = ap.parse_args()
    cfg = load_config(a.config)
    from pyspark.sql import SparkSession, functions as F, types as T
    from pyspark.sql.streaming.state import GroupStateTimeout

    spark = (SparkSession.builder.appName("denguealert-stream").master(a.master or cfg["spark"]["master"])
             .config("spark.jars.packages", KAFKA_PKG)
             .config("spark.sql.shuffle.partitions", 8).getOrCreate())
    kc, fc, lp = cfg["kafka"], cfg["forecast"], cfg["labels"]
    sfx = f".{a.topic_suffix}" if a.topic_suffix else ""
    _ensure_topics(kc["bootstrap_servers"],
                   [f"{kc['topic_reports']}{sfx}", f"{kc['topic_climate']}{sfx}", kc["topic_alerts"]])
    labels_cfg = {k: lp[k] for k in ("K", "k_sigma", "min_history", "min_cases")}
    mdir, source, tag = str(path(cfg, "models")), a.source, a.run_tag
    cp = path(cfg, "processed", "unit_climate_monthly.parquet")
    clim = None
    if cp.exists():
        c = pd.read_parquet(cp)
        clim = climate_climatology(c, tuple(cfg["splits"]["target"]["train"]))
    up = path(cfg, "processed", "units.parquet")
    lat = pd.read_parquet(up).set_index("unit_id")["lat"].to_dict() if up.exists() else {}

    fields = ["type", "unit_id", "country", "origin", "month", "warmup", "sent_ts", "cases",
              "tmean", "tmax", "tmin", "prcp_sum", "rain_days", "max_dry_spell", "rh_mean",
              "n_stations", "climate_coverage"]
    types = {"warmup": T.BooleanType(), "sent_ts": T.LongType()}
    schema = T.StructType([T.StructField(f, types.get(f, T.DoubleType() if f not in
                           ("type", "unit_id", "country", "origin", "month") else T.StringType())) for f in fields])
    raw = (spark.readStream.format("kafka").option("kafka.bootstrap.servers", kc["bootstrap_servers"])
           .option("subscribe", f"{kc['topic_reports']}{sfx},{kc['topic_climate']}{sfx}")
           .option("startingOffsets", "earliest").load())
    msgs = raw.select(F.from_json(F.col("value").cast("string"), schema).alias("m")).select("m.*")

    out_schema = T.StructType([T.StructField(n, t) for n, t in [
        ("unit_id", T.StringType()), ("origin", T.StringType()), ("horizon", T.IntegerType()),
        ("p", T.DoubleType()), ("alert", T.BooleanType()), ("sent_ts", T.LongType()),
        ("scored_ts", T.LongType()), ("latency_ms", T.LongType()), ("run_tag", T.StringType())]])
    state_schema = T.StructType([T.StructField("hist", T.StringType())])

    def fn(key, pdfs, state):
        st = load_state(state.get[0] if state.exists else None)
        country = None
        for pdf in pdfs:
            st = merge(st, pdf)
            country = pdf["country"].iloc[0]
        uid = key[0]
        origins = ready_origins(st, fc["delay"])
        rows = []
        if origins:
            M = _models(mdir, source, fc["horizons"])
            f = features_for(st, uid, country, origins, fc["delay"], fc["horizons"], fc["climate_lags"],
                             clim, lat.get(uid.split("#")[0]), labels_cfg)
            now = int(time.time() * 1000)
            for r in f.itertuples(index=False):
                x = pd.DataFrame([r._asdict()]).reindex(columns=M["cols"])
                p = float(M[int(r.horizon)].predict(x)[0])
                o = r.origin.strftime("%Y-%m-%d")
                sent = int(st["sent"].get(o, now))
                rows.append((uid, o, int(r.horizon), p, p >= M["taus"].get(int(r.horizon), 0.5),
                             sent, now, now - sent, tag))
            st["scored"] = sorted(set(st["scored"]) | set(origins))[-48:]
        state.update((json.dumps(st),))
        yield pd.DataFrame(rows, columns=out_schema.fieldNames())

    alerts = msgs.groupBy("unit_id").applyInPandasWithState(
        fn, out_schema, state_schema, "append", GroupStateTimeout.NoTimeout)

    sink = str(path(cfg, "outputs", "stream", "alerts", mkdir=True))
    prog = path(cfg, "outputs", "stream", f"progress_{tag}.jsonl", mkdir=True)

    def write_batch(df, epoch_id):
        df = df.persist()
        df.write.mode("append").parquet(sink)
        (df.select(F.col("unit_id").alias("key"), F.to_json(F.struct(*df.columns)).alias("value"))
           .write.format("kafka").option("kafka.bootstrap.servers", kc["bootstrap_servers"])
           .option("topic", kc["topic_alerts"]).save())
        df.unpersist()

    q = (alerts.writeStream.outputMode("append").foreachBatch(write_batch)
         .option("checkpointLocation", str(path(cfg, "outputs", "stream", f"checkpoint_{tag}", mkdir=True)))
         .trigger(processingTime=f"{a.trigger} seconds").start())
    print(f"[stream] đang chạy (tag={tag}); Ctrl+C để dừng")
    try:
        while q.isActive:
            time.sleep(a.trigger)
            if q.lastProgress:
                with open(prog, "a") as fh:
                    fh.write(json.dumps(q.lastProgress) + "\n")
    except KeyboardInterrupt:
        q.stop()
    err = q.exception()
    spark.stop()
    if err:
        raise err


if __name__ == "__main__":
    main()
