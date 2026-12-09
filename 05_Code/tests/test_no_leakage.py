"""KIỂM THỬ BẮT BUỘC (spec §4.3): đặc trưng tại gốc t không dùng ca bệnh sau t - delay
và không dùng khí hậu sau tháng t. Cách làm: phá hỏng mọi dữ liệu "tương lai" rồi tính lại;
đặc trưng tại gốc t phải không đổi."""
import numpy as np
import pandas as pd
import pytest

from denguealert.features import build_features, feature_columns
from denguealert.labels import compute_labels

T0 = pd.Timestamp("2008-06-01")


@pytest.mark.parametrize("delay", [0, 1, 2])
def test_features_at_origin_ignore_future(monthly, climate, delay):
    kw = dict(delay=delay, horizons=[1, 2, 3], climate_lags=[0, 1, 2, 3], clim_years=(1997, 2004),
              drop_unlabelled=False)
    f_ok = build_features(compute_labels(monthly), climate, **kw)

    rng = np.random.default_rng(42)
    bad_m = monthly.copy()
    fut_cases = bad_m["month"] > T0 - pd.DateOffset(months=delay)
    bad_m.loc[fut_cases, "cases"] = rng.integers(0, 100000, fut_cases.sum()).astype(float)
    bad_c = climate.copy()
    fut_clim = bad_c["month"] > T0
    for c in ["tmean", "tmax", "tmin", "prcp_sum", "rain_days", "max_dry_spell", "rh_mean"]:
        bad_c.loc[fut_clim, c] = rng.normal(1000, 100, fut_clim.sum())
    f_bad = build_features(compute_labels(bad_m), bad_c, **kw)

    cols = feature_columns(f_ok)
    a = f_ok[f_ok["origin"] == T0].sort_values(["unit_id", "horizon"])[cols].to_numpy(float)
    b = f_bad[f_bad["origin"] == T0].sort_values(["unit_id", "horizon"])[cols].to_numpy(float)
    assert a.shape == b.shape and len(a) > 0
    assert np.allclose(a, b, equal_nan=True), "rò rỉ dữ liệu tương lai vào đặc trưng"
    # và nhãn thì PHẢI đổi được (kiểm tra phép thử có hiệu lực)
    ya = f_ok[f_ok["origin"] == T0]["y"].to_numpy(float)
    yb = f_bad[f_bad["origin"] == T0]["y"].to_numpy(float)
    assert not np.allclose(ya, yb, equal_nan=True)
