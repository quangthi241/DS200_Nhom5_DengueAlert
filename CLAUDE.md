# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

DengueAlert (DS200 final project, group 5): predicts dengue outbreak-threshold crossings 1–3 months ahead from climate data, with cross-country transfer to Vietnam and Southeast Asia. The repo holds the code (`05_Code/`), the LaTeX report (`06_Report/`) and the slides (`07_Slides/`). Docs, comments and report text are in Vietnamese; keep them that way.

The `AGENTS.md` in the parent directory describes an unrelated project (IDM-GUI, Laravel/Vue). None of it applies here.

## Sources of truth

- Methodology: `04_Design/DESIGN_N3_DengueAlert.md` ("spec"; code comments cite it as "spec §x"). To change a method or parameter, edit the spec first, including the decision log in §12, then `configs/default.yaml`, code and report.
- Commands, expected outputs, troubleshooting: `05_Code/RUNBOOK.md`.
- Cuts, reruns and chosen configurations: `$DENGUE_DATA/outputs/budget.md` (outside the repo). Log any new cut there.

## Commands

Run everything from `05_Code/`:

```bash
source env.sh                                   # venv ~/venvs/dengue, Java 17, DENGUE_DATA=~/dengue_data, PYTHONPATH, TZ=UTC
pytest -q                                       # all tests; Spark tests skip without Java
pytest tests/test_no_leakage.py -q              # one file
pytest tests/test_labels.py -k <name>           # one test

python -m denguealert.<package>.<module>        # every pipeline step is a module CLI; order is in RUNBOOK §2–7
(cd docker && docker compose up -d --build)     # Kafka + Spark, needed for S5 streaming
streamlit run src/denguealert/dashboard/app.py
```

Install: `uv pip install -e ".[all]"` (add `.[gru]` for the optional GRU, `.[slides]` for `python-pptx` + `Pillow`). No linter is configured.

Report: `cd 06_Report && latexmk -xelatex main.tex` (needs TeX Live or Overleaf). Slides: `python 07_Slides/build_slides.py`.

## Hard rules

- **Test-set gate.** All choices (thresholds τ, best source group, pooled weight w, hyperparameters) are made on val (2005–2006). `make_report --final` reports test (2007–2010) and is meant to run once. It was already run on 2026-12-10, so do not change the configuration and rerun it; an unavoidable rerun must be justified in `budget.md` and in the report.
- **`make_report` without `--final`** now writes to `06_Report/val_preview/` (gitignored) instead of overwriting the committed test tables and figures in `06_Report/`. Always keep `--final` only for the frozen test report.
- **No hand-typed numbers** in generated report tables; `make_report.py` writes them. E4 (ablation) always reports on val, even with `--final`.
- **Data stays outside the repo**, under `$DENGUE_DATA/{raw,processed,outputs,models}`.

## Architecture

Flow: `ingest/` (downloads) → `jobs/` (Spark batch) → feature store → `experiments/run_e0..e4` → `outputs/preds/*.parquet` → `report/make_report.py` → `06_Report/{tables,figures}`. Stages communicate only through files under `$DENGUE_DATA`. Paths and parameters come from `configs/default.yaml` via `config.py`.

**One implementation, three execution paths.** `labels.compute_labels` and `features.build_unit_features` are pure pandas, per unit. The pandas CLIs, the Spark job (`jobs/build_features.py`, through `applyInPandas`) and streaming (`streaming/state_logic.py`) all call them. Change logic there, never in a Spark- or streaming-only copy. `test_spark_jobs.py` and `test_streaming_logic.py` check the paths agree.

**Leakage contract.** A feature row is (unit, origin month t, horizon h). At origin t, cases are known only up to `t - delay`, climate up to t, and target-month columns (`thr_target`, `z_clim_target`) use prior years only. `test_no_leakage.py` corrupts future data and requires unchanged features. `feature_columns()` treats every numeric column outside `META_COLS`, `split` and `year` as a model input, so a new numeric helper column becomes a feature unless excluded.

**Splits** are assigned by the year of the *target month*, not the origin (`experiments/common.py`). Source countries drop 2007–2010 so that test-period conditions do not leak.

**Models.** B0–B2 baselines, M1 = LightGBM on target data, T0 = source-only zero-shot, T1 = T0 fine-tuned on target, T2 = weighted pooling; one model per horizon. Source groups: a = Latin America, b = a + THA/TWN, c = THA/TWN.

**Report contract (spec §8.1).** Each `tables/*.tex` contains body rows only; headers live in the chapters. Numbers use decimal commas. When changing columns, update `make_report.py`, the chapter header and the spec together.

## Gotchas

- `load_features` prefers `processed/features.parquet` (pandas) over `processed/features/` (Spark). A leftover pandas file silently hides newer Spark output.
- **Reproducibility of `combine_sources`:** Frozen report results (`outputs/preds/`, `outputs/e0/`, `tab_e0_coverage.tex`) were built with code prior to the `combine_sources` fix (commit `aad5b61`, where pure-POWER rows left `climate_coverage` as `NaN`). Because `climate_coverage` and `n_stations` are model features in `models/cols.json`, rebuilding climate/features and retraining on current code may change model metrics slightly and raise VNM E0 coverage from 96% to 100%. Do not retrain after the frozen test gate.
- `run_e3` now saves per-group `models/cols_T1_{grp}.json` alongside legacy `cols.json`; `run_e4` and `stream_score` prefer `cols_T1_{source}.json` and fall back to `cols.json`.
- `stream_score` and `scripts/run_s5.sh` now default to source group **c** (chosen on val) and wait for Spark backlog drain (ignoring lines from previous runs and failing on timeout via `DRAIN_TIMEOUT=300`, `IDLE_POLLS=3`).
- `scripts/run_scaling.sh` now writes S1/S2 benchmark Parquet to `processed/ghcn_parquet_bench/` (`--out` / `--parquet`) so it does not mix global 2001–2010 partitions into the model's `ghcn_parquet/`.
- Benchmark jobs append to `outputs/sys/*.csv`, and streaming appends to `outputs/stream/alerts/`; reruns add rows rather than replace them.
- Raw GHCN CSVs were deleted to save disk. `ghcn_to_parquet` (S1) and the CSV part of `bench_query` (S2) need a fresh download; `processed/ghcn_parquet/` remains.
- `07_Slides/build_slides.py` hardcodes result numbers and uses PNG copies of the figures in `07_Slides/assets/`. Neither follows `make_report`, so update both by hand when results change.
