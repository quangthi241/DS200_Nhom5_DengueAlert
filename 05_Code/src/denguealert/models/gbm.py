"""M1 LightGBM và các thiết lập chuyển giao T0/T1/T2 — spec §6.

  M1: train trên đích (train), early stopping trên đích (val)
  T0: train trên nguồn (train), early stopping trên nguồn (val), dự báo thẳng lên đích (zero-shot)
  T1: khởi tạo từ T0 (init_model) rồi train tiếp trên đích, learning rate = 1/2 gốc, early stopping
      trên val của đích (spec §12)
  T2: gộp nguồn + đích, trọng số mẫu đích w, early stopping trên đích (val)
Mỗi tầm h một mô hình riêng (caller lọc theo horizon trước khi gọi).
"""
from __future__ import annotations

import lightgbm as lgb
import numpy as np
import pandas as pd

from ..features import feature_columns


def common_columns(*dfs: pd.DataFrame) -> list[str]:
    cols = None
    for d in dfs:
        c = [x for x in feature_columns(d) if d[x].notna().any()]
        cols = c if cols is None else [x for x in cols if x in c]
    return cols or []


def _params(base: dict, seed: int, **over) -> dict:
    p = {k: v for k, v in base.items() if k not in ("num_boost_round", "early_stopping_rounds")}
    p.update({"seed": seed, "deterministic": True, "num_threads": base.get("num_threads", 4)})
    p.update(over)
    return p


def train(train_df: pd.DataFrame, val_df: pd.DataFrame | None, cols: list[str], params: dict,
          seed: int = 0, init_model: lgb.Booster | None = None, weight: np.ndarray | None = None,
          num_boost_round: int | None = None, learning_rate: float | None = None) -> lgb.Booster:
    over = {} if learning_rate is None else {"learning_rate": learning_rate}
    p = _params(params, seed, **over)
    dtr = lgb.Dataset(train_df[cols], train_df["y"].astype(int), weight=weight, free_raw_data=False)
    sets, cbs = [dtr], []
    if val_df is not None and len(val_df) and val_df["y"].nunique() > 1:
        sets.append(lgb.Dataset(val_df[cols], val_df["y"].astype(int), reference=dtr))
        cbs.append(lgb.early_stopping(params.get("early_stopping_rounds", 50), verbose=False))
    return lgb.train(p, dtr, num_boost_round=num_boost_round or params.get("num_boost_round", 600),
                     valid_sets=sets[1:] or None, callbacks=cbs, init_model=init_model)


def predict(model: lgb.Booster, df: pd.DataFrame, cols: list[str]) -> np.ndarray:
    return model.predict(df[cols], num_iteration=model.best_iteration or None)


def fit_m1(tgt_tr, tgt_va, cols, params, seed):
    return train(tgt_tr, tgt_va, cols, params, seed)


def fit_t0(src_tr, src_va, cols, params, seed):
    return train(src_tr, src_va, cols, params, seed)


def fit_t1(t0_model, tgt_tr, tgt_va, cols, params, seed, lr: float, rounds: int):
    return train(tgt_tr, tgt_va, cols, params, seed, init_model=t0_model,
                 num_boost_round=rounds, learning_rate=lr)


def fit_t2(src_tr, tgt_tr, tgt_va, cols, params, seed, w_target: float):
    pooled = pd.concat([src_tr, tgt_tr], ignore_index=True)
    w = np.concatenate([np.ones(len(src_tr)), np.full(len(tgt_tr), float(w_target))])
    return train(pooled, tgt_va, cols, params, seed, weight=w)
