from datetime import date, timedelta

import pytest

from xc.analysis.n1 import FIELDS, nearest

DAY = "2026-12-06"


def row(day, value):
    return dict(day=day, **dict.fromkeys(FIELDS, value))


def history():
    return [row(str(date(2025, 1, 1) + timedelta(days=i)), i + 1) for i in range(30)] + [row(DAY, 0)]


def test_rank_before_filter_and_keep_empty():
    rows = history() + [row("2026-12-05", 0)]
    outcomes = {"2025-01-30": dict(best_triangle_km=100, pilot_id="private"),
                "2026-12-05": dict(n_pilots=0, coverage="checked_empty")}
    result = nearest(DAY, rows, outcomes, limit=1)
    first, = result["analogs"]["all"]
    assert first["day"] == "2026-12-05" and first["best_triangle_km"] is None
    assert first["coverage"] == "checked_empty" and first["distance_score"] == 0
    rare, = result["analogs"]["exceptional"]
    assert rare["day"] == "2025-01-30" and "pilot_id" not in rare
    assert rare["main_differences"][0] == "Boundary layer +30.00 m"


def test_no_leakage_or_exceptional_match():
    rows = history()
    base = nearest(DAY, rows, {})
    assert base["analogs"]["exceptional"] == []
    assert base["analogs"]["all"][0]["n_pilots"] is None
    outcomes = {d: dict(best_triangle_km=144) for d in (DAY, "2026-12-07")}
    assert nearest(DAY, rows + [row("2026-12-07", 0)], outcomes) == base
    added = nearest(DAY, rows + [row("2026-12-04", 10000)], {})
    assert added["analogs"] == base["analogs"]
    assert added["coverage"]["scaling_days"] == 30


def test_missing_weather_and_duplicates():
    rows = history()
    assert nearest(DAY, rows[1:], {})["reason"] == "sparse_history"
    assert nearest(DAY, rows[:-1], {})["reason"] == "missing_target_weather"
    with pytest.raises(ValueError, match="duplicate"):
        nearest(DAY, rows + rows, {})
    rows[0]["depth_m"] = None
    assert nearest(DAY, rows, {})["coverage"]["complete_days"] == 29
