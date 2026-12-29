import numpy as np
import pandas as pd

from denguealert.evaluation import metrics as M


def _pred(unit, target, h, p, y=0, onset=0):
    t = pd.Timestamp(target)
    return {"unit_id": unit, "origin": t - pd.DateOffset(months=h), "horizon": h, "target_month": t,
            "p": p, "y_true": y, "onset_target": onset}


def test_lead_time_and_detection_hand_case():
    taus = {1: 0.5, 2: 0.5, 3: 0.5}
    rows = [
        # onset A@2008-07: cảnh báo ở h=3 và h=1 -> lead = 3
        _pred("A", "2008-07-01", 1, 0.9, 1, 1), _pred("A", "2008-07-01", 2, 0.2, 1, 1),
        _pred("A", "2008-07-01", 3, 0.7, 1, 1),
        # onset B@2008-09: chỉ h=1 -> lead = 1
        _pred("B", "2008-09-01", 1, 0.6, 1, 1), _pred("B", "2008-09-01", 2, 0.1, 1, 1),
        # onset C@2009-01: bỏ lỡ -> lead = 0
        _pred("C", "2009-01-01", 1, 0.1, 1, 1),
        # báo động sai ở h=1
        _pred("A", "2008-03-01", 1, 0.8, 0, 0), _pred("B", "2009-03-01", 1, 0.9, 0, 0),
        # báo động sai chỉ ở h=2 (không đếm ở h=1, có đếm khi hợp cả 3 tầm)
        _pred("C", "2009-04-01", 2, 0.85, 0, 0),
    ]
    d = pd.DataFrame(rows)
    lt = M.lead_times(d, taus).set_index("unit_id")["lead"]
    assert lt.to_dict() == {"A": 3, "B": 1, "C": 0}
    ev = M.event_metrics(d, taus)
    assert np.isclose(ev["detection_rate"], 2 / 3)
    assert np.isclose(ev["mean_lead"], 4 / 3)
    # h=1: 2 FP; unit-năm có dòng h=1: A-2008, B-2008, C-2009, B-2009 = 4
    assert np.isclose(ev["false_alarms_per_unit_year"], 2 / 4)
    # hợp cả 3 tầm: 3 FP (A@2008-03, B@2009-03, C@2009-04) trên 4 unit-năm
    assert np.isclose(ev["false_alarms_any_horizon_per_unit_year"], 3 / 4)


def test_threshold_choice():
    y = np.array([0, 0, 1, 1, 0, 1])
    p = np.array([0.1, 0.2, 0.8, 0.9, 0.3, 0.7])
    assert 0.3 < M.choose_threshold_f1(y, p) <= 0.7
    assert M.f1_at(y, p, 0.5)["f1"] == 1.0
    # cost: bỏ lỡ đắt gấp 10 -> τ phải đủ thấp để bắt hết dương
    t = M.choose_threshold_cost(y, p, 10)
    assert (p[y == 1] >= t).all()


def test_cost_curve_and_bootstrap():
    rng = np.random.default_rng(0)
    n = 400
    d = pd.DataFrame({"unit_id": rng.choice(list("ABCDEFGH"), n), "horizon": 1,
                      "target_month": pd.to_datetime(rng.choice(pd.date_range("2005-01-01", periods=48, freq="MS"), n)),
                      "y_true": rng.integers(0, 2, n)})
    d["p"] = np.clip(d["y_true"] * 0.4 + rng.uniform(0, 0.6, n), 0, 1)
    cc = M.cost_curve(d, d, [1, 2, 5, 10])
    assert list(cc["ratio"]) == [1, 2, 5, 10] and (cc["cost_per_unit_year"] >= 0).all()
    est, lo, hi = M.block_bootstrap(d, lambda x: M.pr_auc(x["y_true"], x["p"]), n=200)
    assert lo <= est <= hi
    b = d.assign(p=rng.uniform(0, 1, n), origin=d["target_month"])
    a = d.assign(origin=d["target_month"])
    r = M.paired_bootstrap(a, b, M.pr_auc, n=200)
    assert r["diff"] > 0 and r["p_value"] < 0.05


def test_degenerate_labels_give_nan():
    assert np.isnan(M.pr_auc([0, 0, 0], [0.1, 0.2, 0.3]))


def test_youden_classification_and_bss():
    y = np.array([0, 0, 0, 1, 1, 1])
    p = np.array([0.05, 0.10, 0.30, 0.60, 0.80, 0.90])
    p_ref = np.full(6, 0.5)
    t_yj = M.choose_threshold_youden(y, p)
    assert 0.30 < t_yj <= 0.60
    st = M.classification_at(y, p, t_yj)
    assert st["sensitivity"] == 1.0 and st["specificity"] == 1.0 and st["far"] == 0.0
    assert st["ppv"] == 1.0 and st["accuracy"] == 1.0
    bss = M.brier_skill_score(y, p, p_ref)
    assert bss > 0.5
    assert np.isnan(M.brier_skill_score(y, p, y))
