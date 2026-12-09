"""Dữ liệu tổng hợp nhỏ cho kiểm thử."""
import numpy as np
import pandas as pd
import pytest


def make_monthly(n_units=3, years=(1990, 2012), seed=0, country="VNM"):
    rng = np.random.default_rng(seed)
    rows = []
    months = pd.date_range(f"{years[0]}-01-01", f"{years[1]}-12-01", freq="MS")
    for u in range(n_units):
        base = 20 + 10 * u
        for t, m in enumerate(months):
            seas = base * (1 + 0.8 * np.sin(2 * np.pi * (m.month - 4) / 12))
            spike = 6 if rng.random() < 0.05 else 1
            rows.append({"unit_id": f"{country}|U{u}", "country": country, "adm_name": f"U{u}",
                         "s_res": "Admin1", "month": m, "year": m.year, "cal_month": m.month,
                         "cases": float(rng.poisson(seas * spike))})
    return pd.DataFrame(rows)


def make_climate(monthly, seed=1):
    rng = np.random.default_rng(seed)
    c = monthly[["unit_id", "month"]].drop_duplicates().copy()
    n = len(c)
    c["tmean"] = 25 + 3 * np.sin(2 * np.pi * c["month"].dt.month / 12) + rng.normal(0, 0.5, n)
    c["tmax"], c["tmin"] = c["tmean"] + 5, c["tmean"] - 5
    c["prcp_sum"] = rng.gamma(2, 80, n)
    c["rain_days"] = rng.integers(0, 25, n).astype(float)
    c["max_dry_spell"] = rng.integers(0, 20, n).astype(float)
    c["rh_mean"] = rng.uniform(60, 90, n)
    c["n_stations"], c["climate_coverage"] = 3.0, 0.9
    return c


@pytest.fixture
def monthly():
    return make_monthly()


@pytest.fixture
def climate(monthly):
    return make_climate(monthly)
