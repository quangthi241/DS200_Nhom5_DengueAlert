"""Tiện ích chung cho E1–E4: nạp feature store, gán split, ghi file dự đoán chuẩn (spec §8)."""
from __future__ import annotations

import pandas as pd

from ..config import path, source_split_of_year, split_of_year

PRED_COLS = ["unit_id", "country", "origin", "horizon", "target_month", "y_true", "p", "split",
             "model", "exp", "seed", "source", "k_years", "onset_target"]


def targets(cfg: dict) -> list[str]:
    return cfg["countries"]["target_main"] + cfg["countries"]["target_aux"]


def assign_split(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Split theo NĂM CỦA THÁNG ĐÍCH. Đích dùng splits.target; nguồn dùng quy tắc spec §5."""
    d = df.copy()
    yr = pd.to_datetime(d["target_month"]).dt.year
    tg = d["country"].isin(targets(cfg))
    st = cfg["splits"]["target"]
    d["role"] = tg.map({True: "target", False: "source"})
    d["split"] = [split_of_year(y, st) if t else source_split_of_year(y, cfg)
                  for y, t in zip(yr, tg)]
    return d[d["split"].notna()].reset_index(drop=True)


def load_features(cfg: dict, name: str = "features.parquet") -> pd.DataFrame:
    """name: 'features.parquet' (bản pandas) hoặc 'features' (thư mục Spark, phân vùng country/horizon).
    Nếu file mặc định không có mà thư mục Spark có thì tự dùng thư mục Spark."""
    p = path(cfg, "processed", name)
    if not p.exists() and name == "features.parquet" and path(cfg, "processed", "features").is_dir():
        p = path(cfg, "processed", "features")
    if not p.exists():
        raise FileNotFoundError(f"Chưa có feature store {p}. Chạy bước build_features (RUNBOOK §4).")
    df = pd.read_parquet(p)
    df["country"] = df["country"].astype(str)
    df["horizon"] = df["horizon"].astype(int)
    for c in ("origin", "target_month"):
        df[c] = pd.to_datetime(df[c])
    return assign_split(df, cfg)


def pred_frame(rows: pd.DataFrame, p, model: str, exp: str, seed: int = 0, source: str = "-",
               k_years: int | None = None) -> pd.DataFrame:
    out = rows[["unit_id", "country", "origin", "horizon", "target_month", "split", "onset_target"]].copy()
    out["y_true"] = rows["y"].astype(int).to_numpy()
    out["p"] = p
    out["model"], out["exp"], out["seed"], out["source"] = model, exp, seed, source
    out["k_years"] = -1 if k_years is None else k_years
    return out[PRED_COLS]


def write_preds(cfg: dict, df: pd.DataFrame, exp: str, model: str, source: str = "-", seed: int = 0,
                tag: str = "") -> None:
    name = f"{exp}_{model}_{source}_{seed}{tag}.parquet".replace("|", "-").replace(" ", "")
    out = path(cfg, "outputs", "preds", name, mkdir=True)
    df.to_parquet(out, index=False)
    print(f"  -> {out.name}: {len(df)} dòng")


def by_horizon(df: pd.DataFrame):
    for h, g in df.groupby("horizon"):
        yield int(h), g
