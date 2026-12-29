import numpy as np
import pandas as pd
import pytest
import yaml

from denguealert.config import DEFAULT_CONFIG, load_config
from denguealert.report import make_report as R

NCOLS = {"tab_e0_coverage.tex": 8, "tab_main.tex": 6, "tab_event.tex": 6, "tab_transfer.tex": 6,
         "tab_seasia.tex": 5, "tab_ablation.tex": 5, "tab_sys.tex": 6, "tab_stream.tex": 5}


def _preds(model, exp, country, source="-", seed=0, k=-1, rng=None):
    rows = []
    months = pd.date_range("2005-01-01", "2010-12-01", freq="MS")
    for u in range(6):
        for t in months:
            for h in (1, 2, 3):
                y = int(rng.random() < 0.15)
                rows.append({"unit_id": f"{country}|U{u}", "country": country, "origin": t - pd.DateOffset(months=h),
                             "horizon": h, "target_month": t, "y_true": y,
                             "p": float(np.clip(0.5 * y + rng.uniform(0, 0.5), 0, 1)),
                             "split": "val" if t.year <= 2006 else "test", "model": model, "exp": exp,
                             "seed": seed, "source": source, "k_years": k, "onset_target": float(y and rng.random() < 0.4)})
    return pd.DataFrame(rows)


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    monkeypatch.setenv("DENGUE_DATA", str(tmp_path / "data"))
    cfg = yaml.safe_load(open(DEFAULT_CONFIG))
    cfg["paths"]["report_dir"] = str(tmp_path / "report")
    cf = tmp_path / "c.yaml"
    cf.write_text(yaml.safe_dump(cfg))
    cfg = load_config(cf)
    out = tmp_path / "data" / "outputs"
    (out / "preds").mkdir(parents=True)
    rng = np.random.default_rng(0)
    specs = [("B0", "E1", "-"), ("B1", "E1", "-"), ("B2", "E1", "-"), ("M1", "E2", "-"),
             ("T0", "E3", "a"), ("T1", "E3", "a"), ("T1", "E3", "b"), ("T2w5", "E3", "b"),
             ("M1|full", "E4", "-"), ("M1|no_climate", "E4", "-"), ("M1|ksigma2.5", "E4", "-")]
    for c in ("VNM", "KHM"):
        for m, e, s in specs:
            _preds(m, e, c, s, rng=rng).to_parquet(out / "preds" / f"{e}_{m.replace('|', '-')}_{s}_{c}.parquet")
    for k in (1, 3, 5):
        for m, s in (("M1", "-"), ("T1", "b")):
            _preds(m, "E3curve", "VNM", s, k=k, rng=rng).to_parquet(out / "preds" / f"curve_{m}_{k}.parquet")
    (out / "e0").mkdir()
    pd.DataFrame([{"country": "VNM", "role": "Đích chính", "resolution": "Admin1 × tháng", "years": "1994–2010",
                   "n_units": 64, "labelled": 9969, "onsets": 316, "climate_coverage": 0.87}]).to_csv(out / "e0" / "coverage.csv", index=False)
    (out / "sys").mkdir()
    pd.DataFrame([{"experiment": "S1", "config": "csv->parquet", "workers": w, "seconds": 100 / w ** 0.8}
                  for w in (1, 2, 4)]).to_csv(out / "sys" / "s1.csv", index=False)
    pd.DataFrame([{"target_rate": 500, "achieved_rate": 480.2, "p50_ms": 900, "p95_ms": 2100, "max_lag_s": 3.1}]
                 ).to_csv(out / "sys" / "s5.csv", index=False)
    return R.Ctx(cfg, final=False, n_boot=20)


def test_all_tables_have_contract_columns(ctx):
    R.tab_e0(ctx); cat = R.tab_main_event(ctx); R.tab_transfer(ctx); R.tab_seasia(ctx)
    R.tab_ablation(ctx); R.tab_sys(ctx); R.tab_stream(ctx)
    for name, n in NCOLS.items():
        f = ctx.tables / name
        assert f.exists(), name
        for line in f.read_text().strip().splitlines():
            assert line.endswith("\\\\"), (name, line)
            cells = line[:-2].split(" & ")
            assert len(cells) == n, (name, line)
            body = " ".join(cells)
            assert not any(ch.isdigit() and nx == "." and nn.isdigit()
                           for ch, nx, nn in zip(body, body[1:], body[2:]) if name != "tab_e0_coverage.tex"), line
    abl = (ctx.tables / "tab_ablation.tex").read_text().splitlines()
    assert any("k_\\sigma=2{,}5" in l and l.rstrip("\\").strip().endswith("$^{*}$") for l in abl)   # biến thể nhãn so sánh bằng lift
    assert not any("Bỏ đặc trưng" in l and "$^{*}$" in l for l in abl)
    main = (ctx.tables / "tab_main.tex").read_text()
    assert "T1 fine-tune (nguồn" in main and "{\\scriptsize[" in main
    assert "9.969" in (ctx.tables / "tab_e0_coverage.tex").read_text()      # dấu chấm phân cách nghìn
    assert "87\\%" in (ctx.tables / "tab_e0_coverage.tex").read_text()


def test_val_gate_and_figures(ctx):
    cat = R.catalog(ctx, ["VNM"])
    assert any(k.startswith("T2") for k in cat)
    R.figures(ctx, cat, R.tab_sys(ctx))
    for f in ("fig_e3_curve.pdf", "fig_cost_curve.pdf", "fig_leadtime.pdf", "fig_scaling.pdf"):
        assert (ctx.figs / f).exists(), f
    assert ctx.split == "val"
    assert ctx.tables.parent.name == "val_preview"
    ctx_fin = R.Ctx(ctx.cfg, final=True, n_boot=0)
    assert ctx_fin.tables.name == "tables" and ctx_fin.tables.parent.name != "val_preview"


def test_number_format():
    assert R.fnum(0.7421) == "0,742" and R.fint(12273) == "12.273"
    assert R.fci(0.742, 0.70, 0.78) == "0,742 {\\scriptsize[0,70--0,78]}"
    assert R.fsigned(-0.05) == "$-$0,050"
