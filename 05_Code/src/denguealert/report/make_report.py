"""Sinh bảng/hình cho báo cáo từ outputs/ — đúng hợp đồng spec §8.1.

* Mỗi bảng chỉ chứa dòng thân (ô cách '&', dòng kết thúc '\\\\'); header nằm trong báo cáo.
* Số thập phân dùng dấu phẩy; CI dạng ``0,742 {\\scriptsize[0,70--0,78]}``.
* CỔNG: mọi lựa chọn (nguồn tốt nhất, trọng số w, ngưỡng τ) chỉ dựa trên split val.
  Không có --final: số báo cáo là của val. Có --final: số báo cáo là của test (chỉ chạy 1 lần).
* Thiếu đầu vào -> bỏ qua bảng/hình đó (báo cáo tự hiện ô [--] đỏ).

CLI:  python -m denguealert.report.make_report [--final] [--bootstrap 1000]
"""
from __future__ import annotations

import argparse
import glob
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import load_config, path
from ..evaluation import metrics as M

KEYS = ["unit_id", "country", "origin", "horizon", "target_month", "model", "exp", "source", "k_years"]
MODEL_LABEL = {"B0": "B0 Climatology", "B1": "B1 Persistence", "B2": "B2 Logistic (L2)",
               "M1": "M1 LightGBM", "M2": "M2 GRU", "T0": "T0 zero-shot", "T1": "T1 fine-tune",
               "T2": "T2 gộp có trọng số"}
VAR_LABEL = {"full": "Đầy đủ", "no_climate": "Bỏ đặc trưng khí hậu", "climate_ghcn": "Khí hậu: chỉ GHCN",
             "climate_power": "Khí hậu: chỉ POWER", "climate_both": "Khí hậu: GHCN + POWER",
             "delay0": "Độ trễ báo cáo 0 tháng", "delay1": "Độ trễ báo cáo 1 tháng",
             "delay2": "Độ trễ báo cáo 2 tháng", "ksigma1.5": "Ngưỡng $k_\\sigma=1{,}5$",
             "ksigma2.0": "Ngưỡng $k_\\sigma=2{,}0$", "ksigma2.5": "Ngưỡng $k_\\sigma=2{,}5$",
             "p75": "Ngưỡng phân vị 75"}
LABEL_VARIANTS = {"ksigma1.5", "ksigma2.0", "ksigma2.5", "p75"}
COUNTRY_VI = {"VNM": "Việt Nam", "KHM": "Campuchia", "LAO": "Lào", "PHL": "Philippines",
              "MYS": "Malaysia", "THA": "Thái Lan", "BRA": "Brazil", "COL": "Colombia",
              "MEX": "Mexico", "PER": "Peru", "TWN": "Đài Loan"}


# ------------------------------------------------------------------ định dạng
def fnum(x, nd=3) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "--"
    return f"{x:.{nd}f}".replace(".", ",")


def fsigned(x, nd=3) -> str:
    if x is None or np.isnan(x):
        return "--"
    return ("+" if x >= 0 else "$-$") + fnum(abs(x), nd)


def fint(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def fci(est, lo, hi, nd=3) -> str:
    if np.isnan(est):
        return "--"
    if np.isnan(lo):
        return fnum(est, nd)
    return f"{fnum(est, nd)} {{\\scriptsize[{fnum(lo, 2)}--{fnum(hi, 2)}]}}"


def tex_escape(s: str) -> str:
    for a, b in [("\\", "\\textbackslash{}"), ("&", "\\&"), ("%", "\\%"), ("_", "\\_"), ("#", "\\#")]:
        s = s.replace(a, b)
    return s


def write_rows(outdir: Path, name: str, rows: list[list[str]]) -> None:
    if not rows:
        return
    (outdir / name).write_text("\n".join(" & ".join(r) + " \\\\" for r in rows) + "\n", encoding="utf-8")
    print(f"  bảng {name}: {len(rows)} dòng")


# ------------------------------------------------------------------ dữ liệu
def load_preds(outputs: Path) -> pd.DataFrame:
    files = sorted(glob.glob(str(outputs / "preds" / "*.parquet")))
    if not files:
        return pd.DataFrame()
    d = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    d["target_month"] = pd.to_datetime(d["target_month"])
    return d


def seed_avg(d: pd.DataFrame) -> pd.DataFrame:
    """Trung bình xác suất qua các seed (ensemble seed) cho mỗi dòng dự báo."""
    if d.empty:
        return d
    return (d.groupby(KEYS + ["split"], dropna=False)
             .agg(p=("p", "mean"), y_true=("y_true", "first"), onset_target=("onset_target", "first"))
             .reset_index())


def mean_pr(d: pd.DataFrame) -> float:
    v = [M.pr_auc(g["y_true"], g["p"]) for _, g in d.groupby("horizon")]
    v = [x for x in v if not np.isnan(x)]
    return float(np.mean(v)) if v else np.nan


def pick_best(d: pd.DataFrame, by: list[str]) -> tuple | None:
    """Chọn tổ hợp (vd. nguồn, model) có PR-AUC trung bình 3 tầm cao nhất TRÊN VAL."""
    val = d[d["split"] == "val"]
    if val.empty:
        return None
    scores = {(k[0] if isinstance(k, tuple) and len(by) == 1 else k): mean_pr(g)
              for k, g in val.groupby(by)}
    scores = {k: v for k, v in scores.items() if not np.isnan(v)}
    return max(scores, key=scores.get) if scores else None


class Ctx:
    def __init__(self, cfg, final: bool, n_boot: int):
        self.cfg, self.final, self.n_boot = cfg, final, n_boot
        self.split = "test" if final else "val"
        self.out = path(cfg, "outputs")
        rep = Path(cfg["paths"]["report_dir"])
        out_root = rep if final else (rep / "val_preview")
        self.tables, self.figs = out_root / "tables", out_root / "figures"
        self.tables.mkdir(parents=True, exist_ok=True)
        self.figs.mkdir(parents=True, exist_ok=True)
        self.preds = seed_avg(load_preds(self.out))
        self.main = cfg["countries"]["target_main"]

    def ci(self, d, fn):
        return M.block_bootstrap(d, fn, n=self.n_boot) if self.n_boot > 0 else (fn(d), np.nan, np.nan)


def catalog(ctx: Ctx, countries: list[str]) -> dict[str, pd.DataFrame]:
    """Các mô hình chính cho các nước ``countries``; T0/T1/T2 chọn nguồn (và w) tốt nhất trên val."""
    p = ctx.preds
    if p.empty:
        return {}
    p = p[p["country"].isin(countries) & (p["k_years"] == -1)]
    out = {}
    for m in ["B0", "B1", "B2", "M1", "M2"]:
        d = p[(p["model"] == m) & p["exp"].isin(["E1", "E2"])]
        if not d.empty:
            out[MODEL_LABEL[m]] = d
    e3 = p[p["exp"] == "E3"]
    for m in ["T0", "T1"]:
        d = e3[e3["model"] == m]
        best = pick_best(d, ["source"])
        if best is not None:
            out[f"{MODEL_LABEL[m]} (nguồn {best})"] = d[d["source"] == best]
    d = e3[e3["model"].str.startswith("T2")]
    best = pick_best(d, ["source", "model"])
    if best is not None:
        src, mod = best
        out[f"{MODEL_LABEL['T2']} {mod[2:].replace('w', 'w=')} (nguồn {src})"] = \
            d[(d["source"] == src) & (d["model"] == mod)]
    return out


# ------------------------------------------------------------------ bảng
def tab_e0(ctx: Ctx):
    f = ctx.out / "e0" / "coverage.csv"
    if not f.exists():
        return
    c = pd.read_csv(f)
    rows = [[COUNTRY_VI.get(r.country, r.country), r.role, tex_escape(str(r.resolution)), r.years,
             fint(r.n_units), fint(r.labelled), fint(r.onsets),
             "--" if pd.isna(r.climate_coverage) else f"{fnum(100 * r.climate_coverage, 0)}\\%"]
            for r in c.itertuples()]
    write_rows(ctx.tables, "tab_e0_coverage.tex", rows)


def tab_main_event(ctx: Ctx):
    cat = catalog(ctx, ctx.main)
    rows_main, rows_ev = [], []
    for name, d in cat.items():
        s = d[d["split"] == ctx.split]
        if s.empty:
            continue
        cells = [tex_escape(name)]
        for h in (1, 2, 3):
            g = s[s["horizon"] == h]
            cells.append(fci(*ctx.ci(g, lambda x: M.pr_auc(x["y_true"], x["p"]))) if len(g) else "--")
        sm = M.summarize(s)
        cells.append(fnum(np.nanmean([v["roc_auc"] for v in sm.values()])))
        cells.append(fnum(np.nanmean([v["brier"] for v in sm.values()])))
        rows_main.append(cells)
        taus = M.choose_taus(d[d["split"] == "val"])
        ev = M.event_metrics(s, taus)
        s1 = s[s["horizon"] == 1]
        f1 = M.f1_at(s1["y_true"], s1["p"], taus.get(1, np.inf))["f1"] if len(s1) else np.nan
        rows_ev.append([tex_escape(name), fnum(ev["detection_rate"]), fnum(ev["mean_lead"], 2),
                        fnum(ev["false_alarms_per_unit_year"], 2),
                        fnum(ev["false_alarms_any_horizon_per_unit_year"], 2), fnum(f1)])
    write_rows(ctx.tables, "tab_main.tex", rows_main)
    write_rows(ctx.tables, "tab_event.tex", rows_ev)
    return cat


def tab_transfer(ctx: Ctx):
    p = ctx.preds
    if p.empty:
        return
    p = p[p["country"].isin(ctx.main) & (p["k_years"] == -1)]
    m1 = p[(p["model"] == "M1") & (p["exp"] == "E2") & (p["split"] == ctx.split)]
    m1h = m1[m1["horizon"] == 1]
    m1_h1 = M.pr_auc(m1h["y_true"], m1h["p"]) if len(m1h) else np.nan
    e3 = p[p["exp"] == "E3"]
    rows = []
    for setting in ["T0", "T1", "T2"]:
        for src in sorted(e3["source"].unique()):
            d = e3[(e3["source"] == src) & e3["model"].str.startswith(setting)]
            if d.empty:
                continue
            label = MODEL_LABEL[setting]
            if setting == "T2":
                best = pick_best(d, ["model"])
                if best is None:
                    continue
                d = d[d["model"] == best]
                label += f" ({best[2:].replace('w', 'w=')})"
            s = d[d["split"] == ctx.split]
            prs = [M.pr_auc(g["y_true"], g["p"]) for _, g in sorted(s.groupby("horizon"))]
            prs += [np.nan] * (3 - len(prs))
            rows.append([tex_escape(label), src] + [fnum(x) for x in prs[:3]] + [fsigned(prs[0] - m1_h1)])
    write_rows(ctx.tables, "tab_transfer.tex", rows)


def tab_seasia(ctx: Ctx):
    rows = []
    for iso in ctx.cfg["countries"]["target_aux"]:
        cat = catalog(ctx, [iso])
        if not cat:
            continue
        def h1(prefix):
            for k, d in cat.items():
                if k.startswith(prefix):
                    s = d[(d["split"] == ctx.split) & (d["horizon"] == 1)]
                    return M.pr_auc(s["y_true"], s["p"]) if len(s) else np.nan
            return np.nan
        any_d = next(iter(cat.values()))
        s = any_d[(any_d["split"] == ctx.split) & (any_d["horizon"] == 1)]
        n_on = int(s["onset_target"].eq(1).sum())
        rows.append([COUNTRY_VI.get(iso, iso), fnum(h1("B0")), fnum(h1("M1")), fnum(h1("T1")), fint(n_on)])
    write_rows(ctx.tables, "tab_seasia.tex", rows)


def tab_ablation(ctx: Ctx):
    p = ctx.preds
    if p.empty:
        return
    # spec §12: E4 luôn báo cáo trên VAL, kể cả khi --final
    e4 = p[(p["exp"] == "E4") & p["country"].isin(ctx.main) & (p["split"] == "val")]
    if e4.empty:
        return
    res, lift = {}, {}
    for m, d in e4.groupby("model"):
        v = m.split("|", 1)[1]
        hs = sorted(d.groupby("horizon"))
        res[v] = [M.pr_auc(g["y_true"], g["p"]) for _, g in hs]
        # PR-AUC phụ thuộc tỷ lệ dương: lift = PR-AUC - tỷ lệ dương (h=1)
        g1 = hs[0][1] if hs else d
        lift[v] = res[v][0] - float(np.mean(g1["y_true"])) if hs else np.nan
    full = res.get("full", [np.nan])[0]
    order = [v for v in VAR_LABEL if v in res]
    rows = []
    for v in order:
        if v == "full":
            delta = "--"
        elif v in LABEL_VARIANTS:
            # spec §12: biến thể nhãn đổi tỷ lệ dương -> so sánh lift, đánh dấu (*)
            delta = fsigned(lift[v] - lift.get("full", np.nan)) + "$^{*}$"
        else:
            delta = fsigned(res[v][0] - full)
        rows.append([VAR_LABEL[v]] + [fnum(x) for x in (res[v] + [np.nan] * 3)[:3]] + [delta])
    write_rows(ctx.tables, "tab_ablation.tex", rows)


def tab_sys(ctx: Ctx):
    frames = [pd.read_csv(f) for f in sorted(glob.glob(str(ctx.out / "sys" / "s[1-4].csv")))]
    if not frames:
        return None
    s = pd.concat(frames, ignore_index=True)
    s = s.groupby(["experiment", "config", "workers"], as_index=False)["seconds"].median()
    base = s[s["workers"] == s.groupby(["experiment", "config"])["workers"].transform("min")]
    s = s.merge(base[["experiment", "config", "seconds"]].rename(columns={"seconds": "t1"}),
                on=["experiment", "config"])
    s["speedup"] = s["t1"] / s["seconds"]
    wmin = s.groupby(["experiment", "config"])["workers"].transform("min")
    s["efficiency"] = s["speedup"] / (s["workers"] / wmin)
    rows = [[r.experiment, tex_escape(str(r.config)), str(int(r.workers)), fnum(r.seconds, 1),
             fnum(r.speedup, 2), fnum(r.efficiency, 2)] for r in s.itertuples()]
    write_rows(ctx.tables, "tab_sys.tex", rows)
    return s


def tab_stream(ctx: Ctx):
    f = ctx.out / "sys" / "s5.csv"
    if not f.exists():
        return
    s = pd.read_csv(f)
    rows = [[fint(r.target_rate), fnum(r.achieved_rate, 1), fnum(r.p50_ms, 0), fnum(r.p95_ms, 0),
             fnum(r.max_lag_s, 1)] for r in s.itertuples()]
    write_rows(ctx.tables, "tab_stream.tex", rows)


def tab_monthly_bench(ctx: Ctx, cat: dict[str, pd.DataFrame] | None = None):
    """Bảng chỉ số cấp tháng (ROC-AUC, BSS, Sens, Spec, PPV, Acc) tại h=1 để đối chiếu hệ thống ngoài."""
    cat = catalog(ctx, ctx.main) if cat is None else cat
    b0 = cat.get("B0 Climatology")
    if b0 is None or b0.empty:
        return
    b0_s = b0[b0["split"] == ctx.split]
    if b0_s.empty:
        return
    keys = ["unit_id", "origin", "horizon"]
    targets = [k for pfx in ("M1", "T1", "T2") for k in cat if k.startswith(pfx)]
    rows = []
    for name in targets:
        d = cat[name]
        va1 = d[(d["split"] == "val") & (d["horizon"] == 1)]
        te = d[d["split"] == ctx.split]
        te1 = te[te["horizon"] == 1]
        if va1.empty or te1.empty:
            continue
        bss_h = []
        for h in (1, 2, 3):
            gh = te[te["horizon"] == h]
            bh = b0_s[b0_s["horizon"] == h]
            m = gh[keys + ["y_true", "p"]].merge(bh[keys + ["p"]], on=keys, suffixes=("", "_ref"))
            if len(m):
                bss_h.append(M.brier_skill_score(m["y_true"], m["p"], m["p_ref"]))
        bss1 = bss_h[0] if bss_h else np.nan
        bss_tb = float(np.nanmean(bss_h)) if bss_h else np.nan
        roc1 = M.roc_auc(te1["y_true"], te1["p"])
        taus = [
            ("$\\tau_{F1}$", M.choose_threshold_f1(va1["y_true"], va1["p"])),
            ("$\\tau_{\\text{Youden}}$", M.choose_threshold_youden(va1["y_true"], va1["p"])),
        ]
        lbl = tex_escape(name)
        bss_str = f"{fsigned(bss1)} / {fsigned(bss_tb)}"
        for idx, (tlbl, tau) in enumerate(taus):
            st = M.classification_at(te1["y_true"], te1["p"], tau)
            pct = lambda v: f"{fnum(100 * v, 1)}\\%"
            if idx == 0:
                rows.append([
                    f"\\multirow{{2}}{{*}}{{{lbl}}}", tlbl,
                    f"\\multirow{{2}}{{*}}{{{fnum(roc1)}}}",
                    f"\\multirow{{2}}{{*}}{{{bss_str}}}",
                    pct(st["sensitivity"]), pct(st["specificity"]), pct(st["ppv"]), pct(st["accuracy"]),
                ])
            else:
                rows.append(["", tlbl, "", "", pct(st["sensitivity"]), pct(st["specificity"]),
                             pct(st["ppv"]), pct(st["accuracy"])])
    write_rows(ctx.tables, "tab_monthly_bench.tex", rows)


# ------------------------------------------------------------------ hình
def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.formatter.use_locale": False})
    return plt


def _save(ctx, plt, fig, name):
    fig.tight_layout()
    fig.savefig(ctx.figs / name)
    plt.close(fig)
    print(f"  hình {name}")


def figures(ctx: Ctx, cat: dict | None, sysdf: pd.DataFrame | None):
    plt = _plt()
    f = ctx.out / "e0" / "coverage_by_year.csv"
    if f.exists():
        c = pd.read_csv(f).pivot(index="country", columns="year", values="labelled").fillna(0)
        fig, ax = plt.subplots(figsize=(7, 0.35 * len(c) + 1))
        im = ax.imshow(np.log1p(c.values), aspect="auto", cmap="Blues")
        ax.set_yticks(range(len(c)), [COUNTRY_VI.get(i, i) for i in c.index])
        xt = list(range(0, len(c.columns), 4))
        ax.set_xticks(xt, [c.columns[i] for i in xt])
        fig.colorbar(im, ax=ax, label="log(1 + số unit-tháng có nhãn)")
        _save(ctx, plt, fig, "fig_coverage.pdf")

    p = ctx.preds
    if not p.empty:
        cur = p[(p["exp"] == "E3curve") & p["country"].isin(ctx.main) & (p["split"] == ctx.split)
                & (p["horizon"] == 1)]
        if not cur.empty:
            fig, ax = plt.subplots(figsize=(4.5, 3))
            for m, g in cur.groupby("model"):
                pts = sorted((k, M.pr_auc(x["y_true"], x["p"])) for k, x in g.groupby("k_years"))
                ax.plot(*zip(*pts), marker="o", label=MODEL_LABEL.get(m, m))
            ax.set_xlabel("Số năm dữ liệu train của Việt Nam (k)"); ax.set_ylabel("PR-AUC (h = 1)")
            ax.legend(); _save(ctx, plt, fig, "fig_e3_curve.pdf")

    if cat:
        ratios = ctx.cfg["evaluation"]["cost_ratios"]
        fig, ax = plt.subplots(figsize=(4.5, 3))
        fig2, ax2 = plt.subplots(figsize=(5, 3))
        width, names = 0.8 / max(len(cat), 1), list(cat)
        for i, (name, d) in enumerate(cat.items()):
            val, s = d[d["split"] == "val"], d[d["split"] == ctx.split]
            if val.empty or s.empty:
                continue
            cc = M.cost_curve(val, s, ratios)
            ax.plot(cc["ratio"], cc["cost_per_unit_year"], marker="o", label=name)
            lt = M.lead_times(s, M.choose_taus(val))
            cnt = lt["lead"].value_counts(normalize=True).reindex([0, 1, 2, 3]).fillna(0)
            ax2.bar(np.arange(4) + i * width, cnt.values, width, label=name)
        ax.set_xscale("log"); ax.set_xticks(ratios, [str(r) for r in ratios])
        ax.set_xlabel("$C_{miss}/C_{alarm}$"); ax.set_ylabel("Chi phí / unit-năm"); ax.legend(fontsize=6)
        _save(ctx, plt, fig, "fig_cost_curve.pdf")
        ax2.set_xticks(np.arange(4) + 0.4 - width / 2, ["bỏ lỡ", "1 tháng", "2 tháng", "3 tháng"])
        ax2.set_ylabel("Tỷ lệ onset"); ax2.legend(fontsize=6)
        _save(ctx, plt, fig2, "fig_leadtime.pdf")

        units_p = path(ctx.cfg, "processed", "units.parquet")
        best = next((k for k in cat if k.startswith("T1")), next((k for k in cat if k.startswith("M1")), None))
        if best and units_p.exists():
            s = cat[best]
            s = s[(s["split"] == ctx.split) & (s["horizon"] == 1)]
            if len(s):
                tm = s.groupby("target_month")["y_true"].sum().idxmax()
                g = s[s["target_month"] == tm].merge(pd.read_parquet(units_p)[["unit_id", "lat", "lon"]], on="unit_id")
                fig, ax = plt.subplots(figsize=(3.2, 5))
                sc = ax.scatter(g["lon"], g["lat"], c=g["p"], cmap="Reds", vmin=0, vmax=1,
                                s=40, edgecolors=np.where(g["y_true"] == 1, "black", "none"))
                fig.colorbar(sc, ax=ax, label="P(vượt ngưỡng)")
                ax.set_title(f"{best}, tháng {tm:%m/%Y} (viền đen = vượt ngưỡng thật)", fontsize=7)
                ax.set_xlabel("Kinh độ"); ax.set_ylabel("Vĩ độ")
                _save(ctx, plt, fig, "fig_vn_map.pdf")

    f = ctx.out / "e4" / "shap_t1_h1.csv"
    if f.exists():
        s = pd.read_csv(f).head(15)[::-1]
        fig, ax = plt.subplots(figsize=(5, 4))
        ax.barh(s["feature"], s["mean_abs_shap"], color="#2F5BB7")
        ax.set_xlabel("Trung bình |SHAP| (log-odds)")
        _save(ctx, plt, fig, "fig_shap.pdf")

    if sysdf is not None and not sysdf.empty:
        fig, ax = plt.subplots(figsize=(4.5, 3))
        for (e, c), g in sysdf.groupby(["experiment", "config"]):
            if g["workers"].nunique() > 1:
                ax.plot(g["workers"], g["speedup"], marker="o", label=f"{e} {c}")
        w = sorted(sysdf["workers"].unique())
        ax.plot(w, [x / w[0] for x in w], "k--", lw=0.8, label="lý tưởng")
        ax.set_xlabel("Số luồng (local[N])"); ax.set_ylabel("Speedup"); ax.legend(fontsize=6)
        _save(ctx, plt, fig, "fig_scaling.pdf")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config")
    ap.add_argument("--final", action="store_true", help="báo cáo số trên TEST (chỉ chạy 1 lần ở cuối)")
    ap.add_argument("--bootstrap", type=int, help="số lần bootstrap (mặc định theo config; 0 = tắt CI)")
    a = ap.parse_args()
    cfg = load_config(a.config)
    nb = cfg["evaluation"]["bootstrap_n"] if a.bootstrap is None else a.bootstrap
    ctx = Ctx(cfg, a.final, nb)
    print(f"[make_report] split báo cáo = {ctx.split.upper()} -> {ctx.tables.parent}")
    note = ("tập kiểm tra (test)" if a.final else
            "\\textcolor{warnorange}{tập validation --- chưa chạy \\texttt{--final}}")
    (ctx.tables / "split_note.tex").write_text(note + "\n", encoding="utf-8")
    tab_e0(ctx)
    cat = tab_main_event(ctx)
    tab_monthly_bench(ctx, cat)
    tab_transfer(ctx)
    tab_seasia(ctx)
    tab_ablation(ctx)
    sysdf = tab_sys(ctx)
    tab_stream(ctx)
    figures(ctx, cat, sysdf)


if __name__ == "__main__":
    main()
