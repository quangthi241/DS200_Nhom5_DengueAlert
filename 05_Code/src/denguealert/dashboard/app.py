"""Dashboard Streamlit — DengueAlert.

Chạy:  DENGUE_DATA=~/dengue_data streamlit run src/denguealert/dashboard/app.py
Đọc outputs/preds (batch) và outputs/stream/alerts (streaming), processed/units.parquet (tâm đơn vị).
Mặc định chỉ hiển thị split VAL; tick "Hiện test" chỉ sau khi đã chạy make_report --final.
"""
from __future__ import annotations

import glob
import json

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from denguealert.config import load_config, path
from denguealert.evaluation import metrics as M

st.set_page_config(page_title="DengueAlert", layout="wide")
cfg = load_config()


@st.cache_data
def load_preds():
    fs = glob.glob(str(path(cfg, "outputs", "preds", "*.parquet")))
    if not fs:
        return pd.DataFrame()
    d = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
    d["target_month"] = pd.to_datetime(d["target_month"])
    d["name"] = d["model"] + np.where(d["source"] != "-", " (" + d["source"] + ")", "")
    return d


@st.cache_data
def load_units():
    p = path(cfg, "processed", "units.parquet")
    return pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=["unit_id", "lat", "lon"])


preds, units = load_preds(), load_units()
st.title("DengueAlert — cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết")
tab_map, tab_lead, tab_cost, tab_sys, tab_live = st.tabs(
    ["Bản đồ nguy cơ", "Lead time", "Đường cong chi phí", "Hiệu năng hệ thống", "Streaming"])

if preds.empty:
    st.warning("Chưa có outputs/preds. Chạy E1–E3 theo RUNBOOK.")
else:
    with st.sidebar:
        country = st.selectbox("Nước", sorted(preds["country"].unique()),
                               index=sorted(preds["country"].unique()).index("VNM") if "VNM" in set(preds["country"]) else 0)
        show_test = st.checkbox("Hiện test (chỉ sau make_report --final)", value=False)
        split = "test" if show_test else "val"
        base = preds[(preds["country"] == country) & (preds["k_years"] == -1) & preds["exp"].isin(["E1", "E2", "E3"])]
        model = st.selectbox("Mô hình", sorted(base["name"].unique()))
        horizon = st.radio("Tầm dự báo (tháng)", [1, 2, 3], horizontal=True)
    d = base[base["name"] == model].groupby(
        ["unit_id", "origin", "horizon", "target_month", "split"], as_index=False).agg(
        p=("p", "mean"), y_true=("y_true", "first"), onset_target=("onset_target", "first"))
    val, cur = d[d["split"] == "val"], d[d["split"] == split]
    taus = M.choose_taus(val) if len(val) else {}

    with tab_map:
        months = sorted(cur["target_month"].unique())
        if months:
            tm = st.select_slider("Tháng đích", options=months, value=months[len(months) // 2],
                                  format_func=lambda x: pd.Timestamp(x).strftime("%m/%Y"))
            g = cur[(cur["target_month"] == tm) & (cur["horizon"] == horizon)].merge(units, on="unit_id", how="left")
            g["thực tế"] = np.where(g["y_true"] == 1, "vượt ngưỡng", "bình thường")
            fig = px.scatter_geo(g.dropna(subset=["lat"]), lat="lat", lon="lon", color="p", symbol="thực tế",
                                 hover_name="unit_id", color_continuous_scale="Reds", range_color=(0, 1),
                                 fitbounds="locations", height=600)
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"Ngưỡng cảnh báo τ_h (chọn trên val): {taus.get(horizon, float('nan')):.3f}")

    with tab_lead:
        lt = M.lead_times(cur, taus)
        if len(lt):
            st.plotly_chart(px.histogram(lt, x="lead", nbins=4, title="Số tháng báo trước mỗi onset (0 = bỏ lỡ)"),
                            use_container_width=True)
            st.json(M.event_metrics(cur, taus))

    with tab_cost:
        if len(val) and len(cur):
            cc = M.cost_curve(val, cur, cfg["evaluation"]["cost_ratios"], horizon)
            st.plotly_chart(px.line(cc, x="ratio", y="cost_per_unit_year", markers=True, log_x=True,
                                    labels={"ratio": "C_miss / C_alarm"}), use_container_width=True)
            st.dataframe(cc)

with tab_sys:
    fs = sorted(glob.glob(str(path(cfg, "outputs", "sys", "s*.csv"))))
    for f in fs:
        st.subheader(f.rsplit("/", 1)[-1])
        st.dataframe(pd.read_csv(f))

with tab_live:
    ap = path(cfg, "outputs", "stream", "alerts")
    if ap.exists():
        al = pd.read_parquet(ap).sort_values("scored_ts", ascending=False)
        if "run_tag" in al.columns and al["run_tag"].notna().any():
            tags = sorted(al["run_tag"].dropna().astype(str).unique())
            sel_tag = st.selectbox("Lần chạy (run_tag)", tags)
            al = al[al["run_tag"].astype(str) == sel_tag]
        hide_amp = st.checkbox("Ẩn đơn vị nhân bản đo tải (#k)", value=True)
        if hide_amp and "unit_id" in al.columns:
            al = al[~al["unit_id"].astype(str).str.contains("#", regex=False)]
        c1, c2, c3 = st.columns(3)
        c1.metric("Số dự báo đã chấm", len(al))
        c2.metric("Độ trễ p50 (ms)", f"{al['latency_ms'].median():.0f}" if len(al) else "--")
        c3.metric("Cảnh báo đang bật", int(al["alert"].sum()) if len(al) else 0)
        st.dataframe(al[al["alert"]].head(200) if len(al) else al)
        if st.button("Làm mới"):
            st.rerun()
    else:
        st.info("Chưa có outputs/stream/alerts — chạy stream_score + producer (RUNBOOK §8).")
