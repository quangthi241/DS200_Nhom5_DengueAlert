"""Sinh chuỗi thông điệp mô phỏng giám sát (dùng chung cho producer và kiểm thử).

Mỗi tháng mô phỏng t (gốc dự báo), với mỗi đơn vị:
  * 1 bản tin "report": số ca của tháng t - delay  (độ trễ báo cáo, spec §4.3)
  * 1 bản tin "climate": khí hậu tháng t
Các tháng trước ``score_from`` được gửi như dữ liệu nền (warm-up) để trạng thái đủ 5 năm lịch sử.
Khuếch đại ×N: nhân bản đơn vị với hậu tố '#k' để đo thông lượng (S5).
"""
from __future__ import annotations

from typing import Iterator

import numpy as np
import pandas as pd

CLIMATE_FIELDS = ["tmean", "tmax", "tmin", "prcp_sum", "rain_days", "max_dry_spell", "rh_mean",
                  "n_stations", "climate_coverage"]


def _clean(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    return float(v) if isinstance(v, (np.floating, np.integer)) else v


def iter_messages(monthly: pd.DataFrame, climate: pd.DataFrame | None, start: str, end: str,
                  score_from: str, delay: int = 1, amplify: int = 1) -> Iterator[dict]:
    monthly = monthly.copy()
    monthly["month"] = pd.to_datetime(monthly["month"])
    cases = monthly.set_index(["unit_id", "month"])["cases"]
    country = monthly.groupby("unit_id")["country"].first()
    clim = None
    if climate is not None:
        c = climate.copy()
        c["month"] = pd.to_datetime(c["month"])
        clim = c.set_index(["unit_id", "month"])
    units = sorted(country.index)
    sf = pd.Timestamp(score_from)
    for t in pd.date_range(start, end, freq="MS"):
        rep_m = t - pd.DateOffset(months=delay)
        for k in range(amplify):
            for u in units:
                uid = u if k == 0 else f"{u}#{k}"
                base = {"unit_id": uid, "country": country[u], "origin": t.strftime("%Y-%m-%d"),
                        "warmup": bool(t < sf)}
                cv = cases.get((u, rep_m), np.nan)
                yield dict(base, type="report", month=rep_m.strftime("%Y-%m-%d"), cases=_clean(cv))
                if clim is not None and (u, t) in clim.index:
                    row = clim.loc[(u, t)]
                    yield dict(base, type="climate", month=t.strftime("%Y-%m-%d"),
                               **{f: _clean(row[f]) if f in row else None for f in CLIMATE_FIELDS})
