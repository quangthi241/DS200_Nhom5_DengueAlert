"""Streaming phải cho ra ĐÚNG đặc trưng như batch tại cùng gốc (cùng hàm build_unit_features)."""
import numpy as np
import pandas as pd

from conftest import make_climate, make_monthly
from denguealert.features import build_features, climate_climatology, feature_columns
from denguealert.labels import compute_labels
from denguealert.streaming.messages import iter_messages
from denguealert.streaming.state_logic import features_for, load_state, merge, ready_origins


def test_stream_features_equal_batch():
    m = make_monthly(n_units=1, years=(1995, 2009))
    c = make_climate(m)
    msgs = pd.DataFrame(list(iter_messages(m, c, "1996-01", "2008-12", "2008-06", delay=1)))
    msgs["sent_ts"] = 1
    st = load_state(None)
    for _, batch in msgs.groupby("origin", sort=True):
        st = merge(st, batch)
    origins = ready_origins(st, 1)
    assert "2008-06-01" in origins and "2008-05-01" not in origins       # warm-up không chấm
    clim = climate_climatology(c, (1997, 2004))
    lab_cfg = dict(K=5, k_sigma=2.0, min_history=3, min_cases=10)
    fs = features_for(st, "VNM|U0", "VNM", ["2008-06-01"], 1, [1, 2, 3], [0, 1, 2, 3],
                      clim.drop(columns=[]), None, lab_cfg)
    fb = build_features(compute_labels(m), c, 1, [1, 2, 3], [0, 1, 2, 3], (1997, 2004), drop_unlabelled=False)
    fb = fb[fb["origin"] == pd.Timestamp("2008-06-01")]
    cols = [x for x in feature_columns(fb) if x not in ("abs_lat", "hemisphere", "n_stations", "climate_coverage")]
    a = fs.sort_values("horizon")[cols].to_numpy(float)
    b = fb.sort_values("horizon")[cols].to_numpy(float)
    assert a.shape == b.shape == (3, len(cols))
    assert np.allclose(a, b, equal_nan=True)
