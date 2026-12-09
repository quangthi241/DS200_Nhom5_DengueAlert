import numpy as np
import pandas as pd

from denguealert.labels import compute_labels


def _one_unit(cases_by_year, month=7):
    rows = []
    for y, c in cases_by_year.items():
        for m in range(1, 13):
            rows.append({"unit_id": "X|A", "country": "X", "month": pd.Timestamp(y, m, 1), "year": y,
                         "cal_month": m, "cases": float(c if m == month else 50)})
    return pd.DataFrame(rows)


def test_threshold_formula_uses_previous_K_years_only():
    vals = {2000: 10, 2001: 20, 2002: 30, 2003: 40, 2004: 50, 2005: 60, 2006: 1000}
    lab = compute_labels(_one_unit(vals), K=5, k_sigma=2.0, min_history=3, min_cases=10)
    r = lab[(lab["year"] == 2006) & (lab["cal_month"] == 7)].iloc[0]
    z = np.log1p([20, 30, 40, 50, 60])                       # 2001..2005, không gồm 2000 và 2006
    assert np.isclose(r["thr"], z.mean() + 2 * z.std(ddof=1))
    assert np.isclose(r["clim_mean"], z.mean())
    assert r["exceed"] == 1.0


def test_min_history_gives_nan():
    lab = compute_labels(_one_unit({2000: 10, 2001: 20, 2002: 30, 2003: 40}), K=5, min_history=3)
    jul = lab[lab["cal_month"] == 7].set_index("year")
    assert np.isnan(jul.loc[2001, "thr"]) and np.isnan(jul.loc[2002, "thr"])
    assert not np.isnan(jul.loc[2003, "thr"])
    assert np.isnan(jul.loc[2002, "exceed"])


def test_min_cases_blocks_exceed():
    vals = {2000: 1, 2001: 1, 2002: 1, 2003: 1, 2004: 8}       # vượt thống kê nhưng < 10 ca
    lab = compute_labels(_one_unit(vals), K=5, min_history=3, min_cases=10)
    r = lab[(lab["year"] == 2004) & (lab["cal_month"] == 7)].iloc[0]
    assert r["z"] > r["thr"] and r["exceed"] == 0.0


def test_onset_requires_previous_month_zero(monthly):
    lab = compute_labels(monthly)
    g = lab[lab["unit_id"] == lab["unit_id"].iloc[0]].reset_index(drop=True)
    prev = g["exceed"].shift(1)
    on = g["onset"] == 1
    assert ((g.loc[on, "exceed"] == 1) & (prev[on] == 0)).all()
    assert g.loc[prev.isna() & g["exceed"].notna(), "onset"].isna().all()


def test_quantile_method():
    vals = {2000: 10, 2001: 20, 2002: 30, 2003: 40, 2004: 50, 2005: 60}
    lab = compute_labels(_one_unit(vals), method="quantile", q=0.75)
    r = lab[(lab["year"] == 2005) & (lab["cal_month"] == 7)].iloc[0]
    assert np.isclose(r["thr"], np.quantile(np.log1p([10, 20, 30, 40, 50]), 0.75))
