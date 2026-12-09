"""E0 — kiểm toán dữ liệu (spec §8): độ phủ theo nước, nhãn, onset, độ phủ khí hậu, ghép tên.

Đầu ra: outputs/e0/coverage.csv, coverage_by_year.csv, split_stats.csv, unmatched_units.csv
CLI:  python -m denguealert.experiments.run_e0
"""
from __future__ import annotations

import argparse

import pandas as pd

from ..config import load_config, path, source_split_of_year, split_of_year
from .common import targets


def coverage(lab: pd.DataFrame, cfg: dict, climate: pd.DataFrame | None) -> pd.DataFrame:
    c = cfg["countries"]
    role = {k: "Đích chính" for k in c["target_main"]}
    role.update({k: "Đích phụ" for k in c["target_aux"]})
    rows = []
    for iso, g in lab.groupby("country"):
        labelled = g[g["exceed"].notna()]
        cov = float("nan")
        if climate is not None and len(labelled):
            j = labelled.merge(climate[["unit_id", "month", "climate_coverage"]], on=["unit_id", "month"], how="left")
            cov = float(j["climate_coverage"].notna().mean())
        rows.append({"country": iso, "role": role.get(iso, "Nguồn"),
                     "resolution": "/".join(sorted(g["s_res"].dropna().unique())) + " × tháng",
                     "years": f"{g['year'].min()}–{g['year'].max()}",
                     "n_units": g["unit_id"].nunique(), "labelled": len(labelled),
                     "onsets": int(g["onset"].eq(1).sum()), "climate_coverage": cov})
    order = {"Đích chính": 0, "Đích phụ": 1, "Nguồn": 2}
    return pd.DataFrame(rows).sort_values(["role", "labelled"], key=lambda s: s.map(order) if s.name == "role" else -s)


def split_stats(lab: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    tg = set(targets(cfg))
    d = lab[lab["exceed"].notna()].copy()
    d["split"] = [split_of_year(y, cfg["splits"]["target"]) if c in tg else source_split_of_year(y, cfg)
                  for y, c in zip(d["year"], d["country"])]
    return (d.groupby(["country", "split"])
             .agg(labelled=("exceed", "size"), positive_rate=("exceed", "mean"),
                  onsets=("onset", lambda s: int(s.eq(1).sum())))
             .reset_index())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    a = ap.parse_args()
    cfg = load_config(a.config)
    lab = pd.read_parquet(path(cfg, "processed", "labels.parquet"))
    cp = path(cfg, "processed", "unit_climate_monthly.parquet")
    climate = pd.read_parquet(cp) if cp.exists() else None
    outd = path(cfg, "outputs", "e0", mkdir=True)
    outd.mkdir(parents=True, exist_ok=True)
    cov = coverage(lab, cfg, climate)
    cov.to_csv(outd / "coverage.csv", index=False)
    (lab[lab["exceed"].notna()].groupby(["country", "year"]).size().rename("labelled")
        .reset_index().to_csv(outd / "coverage_by_year.csv", index=False))
    split_stats(lab, cfg).to_csv(outd / "split_stats.csv", index=False)
    up = path(cfg, "processed", "units.parquet")
    if up.exists():
        u = pd.read_parquet(up)
        u[u["lat"].isna()].to_csv(outd / "unmatched_units.csv", index=False)
        print(f"[E0] ghép tên: {u['lat'].notna().sum()}/{len(u)} đơn vị có tâm")
    print(cov.to_string(index=False))


if __name__ == "__main__":
    main()
