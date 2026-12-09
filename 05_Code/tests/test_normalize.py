import pandas as pd

from denguealert.normalize import complete_grid, filter_units, normalize_frame


def _rec(start, end, cases, t_res, uuid="S1", name="A"):
    return {"adm_0_name": "X", "adm_1_name": name, "adm_2_name": None, "full_name": f"X, {name}",
            "ISO_A0": "XXX", "calendar_start_date": start, "calendar_end_date": end, "Year": int(start[:4]),
            "dengue_total": cases, "S_res": "Admin1", "T_res": t_res, "UUID": uuid}


def test_weeks_aggregate_and_take_priority_over_month():
    weeks = [("2001-01-01", "2001-01-07"), ("2001-01-08", "2001-01-14"), ("2001-01-15", "2001-01-21"),
             ("2001-01-22", "2001-01-28")]
    recs = [_rec(s, e, 10, "Week") for s, e in weeks]
    recs.append(_rec("2001-01-08", "2001-01-14", 99, "Week", uuid="S2"))      # trùng tuần -> max
    recs.append(_rec("2001-01-01", "2001-01-31", 5, "Month"))                  # bị chuỗi tuần thắng
    recs.append(_rec("2001-02-01", "2001-02-28", 7, "Month"))
    out = normalize_frame(pd.DataFrame(recs)).set_index("month")
    assert out.loc[pd.Timestamp("2001-01-01"), "cases"] == 10 + 99 + 10 + 10
    assert out.loc[pd.Timestamp("2001-02-01"), "cases"] == 7
    assert out["unit_id"].iloc[0] == "XXX|X, A"


def test_incomplete_weekly_month_falls_back_to_month_record():
    recs = [_rec("2001-03-05", "2001-03-11", 10, "Week"), _rec("2001-03-01", "2001-03-31", 40, "Month")]
    out = normalize_frame(pd.DataFrame(recs))
    assert out["cases"].tolist() == [40]


def test_grid_and_filter():
    recs = [_rec("2001-01-01", "2001-01-31", 5, "Month"), _rec("2001-04-01", "2001-04-30", 5, "Month")]
    g = complete_grid(normalize_frame(pd.DataFrame(recs)))
    assert len(g) == 4 and g["cases"].isna().sum() == 2
    assert filter_units(g, {"XXX"}, 5, 60, 10).empty          # nguồn: < 60 tháng -> loại
    assert len(filter_units(g, set(), 5, 60, 10)) == 4         # đích: giữ nguyên
