"""Logic trạng thái theo đơn vị cho streaming — pandas thuần, kiểm thử được không cần Spark.

Trạng thái = lịch sử tháng gần nhất (tối đa HIST_MONTHS) của 1 đơn vị: cases + khí hậu.
Khi tại gốc t đã có cả số ca tháng t - delay và khí hậu tháng t, và t chưa chấm điểm và không
phải warm-up -> dựng đặc trưng bằng CHÍNH ``build_unit_features`` (giống batch) rồi chấm điểm.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from ..features import build_unit_features
from ..labels import compute_labels
from .messages import CLIMATE_FIELDS

HIST_MONTHS = 96


def load_state(js: str | None) -> dict:
    return json.loads(js) if js else {"rows": {}, "scored": [], "sent": {}}


def merge(state: dict, msgs: pd.DataFrame) -> dict:
    for r in msgs.to_dict("records"):
        row = state["rows"].setdefault(r["month"], {})
        if r["type"] == "report":
            row["cases"] = r.get("cases")
        else:
            for f in CLIMATE_FIELDS:
                row[f] = r.get(f)
        if not r.get("warmup", False):
            o = r["origin"]
            state["sent"][o] = max(state["sent"].get(o, 0), int(r.get("sent_ts") or 0))
    keep = sorted(state["rows"])[-HIST_MONTHS:]
    state["rows"] = {k: state["rows"][k] for k in keep}
    return state


def ready_origins(state: dict, delay: int) -> list[str]:
    out = []
    for o in sorted(state["sent"]):
        if o in state["scored"]:
            continue
        t = pd.Timestamp(o)
        rep = (t - pd.DateOffset(months=delay)).strftime("%Y-%m-%d")
        if rep in state["rows"] and "cases" in state["rows"][rep] and "tmean" in state["rows"].get(o, {}):
            out.append(o)
        elif rep in state["rows"] and "cases" in state["rows"][rep] and not any(
                "tmean" in v for v in state["rows"].values()):
            out.append(o)                     # luồng không có khí hậu
    return out


def features_for(state: dict, unit_id: str, country: str, origins: list[str], delay: int, horizons: list[int],
                 climate_lags: list[int], clim: pd.DataFrame | None, lat: float | None, labels_cfg: dict) -> pd.DataFrame:
    h = pd.DataFrame.from_dict(state["rows"], orient="index")
    h.index = pd.to_datetime(h.index)
    idx = pd.date_range(h.index.min(), h.index.max(), freq="MS")
    h = h.reindex(idx)
    h.index.name = "month"
    g = h.reset_index()
    if "cases" not in g:
        g["cases"] = np.nan
    g["cases"] = pd.to_numeric(g["cases"], errors="coerce")
    base_uid = unit_id.split("#")[0]
    g["unit_id"], g["country"], g["year"], g["cal_month"] = unit_id, country, g["month"].dt.year, g["month"].dt.month
    # chỉ dùng ca bệnh đã biết; tháng >= gốc - delay + 1 chưa có (NaN) nên không rò rỉ
    g = compute_labels(g, **labels_cfg)
    vars_ = [v for v in CLIMATE_FIELDS[:7] if v in g and g[v].notna().any()]
    for v in vars_:
        g[v] = pd.to_numeric(g[v], errors="coerce")
    if clim is not None and len(vars_):
        cc = clim[clim["unit_id"] == base_uid].drop(columns="unit_id")
        g = g.merge(cc, on="cal_month", how="left")
    g["lat"] = lat if lat is not None else np.nan
    f = build_unit_features(g, delay, horizons, climate_lags, vars_)
    f = f[f["origin"].isin(pd.to_datetime(origins))]
    return f
