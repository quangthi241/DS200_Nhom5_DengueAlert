import numpy as np
import pandas as pd

from denguealert.features import build_features, feature_columns
from denguealert.labels import compute_labels


def test_shapes_and_lags(monthly, climate):
    lab = compute_labels(monthly)
    f = build_features(lab, climate, delay=1, horizons=[1, 2, 3], climate_lags=[0, 1, 2, 3],
                       clim_years=(1997, 2004), drop_unlabelled=False)
    assert set(f["horizon"]) == {1, 2, 3}
    assert len(f) == 3 * len(lab)
    u = lab[lab["unit_id"] == "VNM|U0"].sort_values("month").reset_index(drop=True)
    fu = f[(f["unit_id"] == "VNM|U0") & (f["horizon"] == 2)].sort_values("origin").reset_index(drop=True)
    assert np.allclose(fu["z_lag1"].iloc[5:], u["z"].shift(1).iloc[5:], equal_nan=True)
    assert np.allclose(fu["z_lag3"].iloc[5:], u["z"].shift(3).iloc[5:], equal_nan=True)
    ok = fu["target_month"].notna()
    assert (fu.loc[ok, "target_month"] == fu.loc[ok, "origin"] + pd.DateOffset(months=2)).all()
    assert np.allclose(fu["y"], u["exceed"].shift(-2), equal_nan=True)
    cols = feature_columns(f)
    assert "y" not in cols and "onset_target" not in cols
    assert {"tmean_lag0", "prcp_sum_anom_lag3", "thr_target", "z_clim_target"} <= set(cols)


def test_no_climate_option(monthly, climate):
    f = build_features(compute_labels(monthly), climate, 1, [1], [0, 1], (1997, 2004), use_climate=False)
    assert not any(c.startswith("tmean") for c in f.columns)
