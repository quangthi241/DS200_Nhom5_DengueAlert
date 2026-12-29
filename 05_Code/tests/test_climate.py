import numpy as np
import pandas as pd

from denguealert.climate import (combine_sources, haversine_km, idw_unit_monthly, longest_run,
                                 monthly_from_daily, unit_station_map)


def test_longest_run_and_monthly():
    assert longest_run(np.array([1, 1, 0, 1, 1, 1, 0], bool)) == 3
    dates = pd.date_range("2005-01-01", "2005-01-31")
    prcp = np.zeros(31); prcp[[0, 10, 20]] = 5.0          # chuỗi khô dài nhất = 10 (ngày 11..20)
    d = pd.DataFrame({"sid": "S", "date": dates, "tmax": 30.0, "tmin": 20.0, "prcp": prcp})
    m = monthly_from_daily(d, "sid").iloc[0]
    assert m["tmean"] == 25.0 and m["prcp_sum"] == 15.0 and m["rain_days"] == 3
    assert m["max_dry_spell"] == 10 and np.isclose(m["coverage"], 1.0)


def test_idw_inverse_square_and_k():
    sm = pd.DataFrame({"station_id": ["A", "B", "C", "D"], "month": pd.Timestamp("2005-01-01"),
                       "tmean": [20.0, 30.0, 99.0, 50.0], "coverage": [1.0, 1.0, 1.0, 0.2]})
    smap = pd.DataFrame({"unit_id": "U", "station_id": ["A", "B", "C", "D"],
                         "dist_km": [10.0, 20.0, 140.0, 0.5], "rank": [1, 2, 3, 0]})
    r = idw_unit_monthly(sm, smap, k=2).iloc[0]          # D bị loại vì coverage < 0,5; giữ A, B
    w = np.array([1 / 10 ** 2, 1 / 20 ** 2])
    assert np.isclose(r["tmean"], (20 * w[0] + 30 * w[1]) / w.sum())
    assert r["n_stations"] == 2


def test_station_map_radius():
    units = pd.DataFrame({"unit_id": ["U"], "lat": [21.0], "lon": [105.8]})
    st = pd.DataFrame({"station_id": ["near", "far"], "lat": [21.5, 30.0], "lon": [105.8, 105.8]})
    m = unit_station_map(units, st, radius_km=150)
    assert m["station_id"].tolist() == ["near"]
    assert np.isclose(m["dist_km"].iloc[0], haversine_km(21.0, 105.8, 21.5, 105.8))


def test_combine_both_fills_from_power():
    k = {"unit_id": "U", "month": pd.Timestamp("2005-01-01")}
    g = pd.DataFrame([dict(k, tmean=25.0, prcp_sum=np.nan, climate_coverage=0.9, n_stations=2.0,
                           climate_source="ghcn")])
    p = pd.DataFrame([dict(k, tmean=26.0, prcp_sum=100.0, rh_mean=80.0, climate_coverage=1.0,
                           n_stations=0.0, climate_source="power"),
                      dict(k, month=pd.Timestamp("2005-02-01"), tmean=27.0, prcp_sum=50.0, rh_mean=70.0,
                           climate_coverage=1.0, n_stations=0.0, climate_source="power")])
    c = combine_sources(g, p, "both").sort_values("month").reset_index(drop=True)
    assert c.loc[0, "tmean"] == 25.0 and c.loc[0, "prcp_sum"] == 100.0 and c.loc[0, "rh_mean"] == 80.0
    assert c.loc[0, "climate_coverage"] == 0.9 and c.loc[0, "n_stations"] == 2.0
    assert c.loc[1, "climate_source"] == "power" and c.loc[1, "tmean"] == 27.0
    assert c.loc[1, "climate_coverage"] == 1.0 and c.loc[1, "n_stations"] == 0.0
