from xc.analysis.l3 import window, sensitivity


def test_gap_heating_and_unsupported_end():
    rows = [dict(valid_utc=f"2025-04-01T{h}:00Z", heat=40, growth=100, depth=800,
                 shear=3, wind=5) for h in range(16, 21)]
    rows[2]["heat"] = -1
    assert window(rows)["duration_min"] == 60
    rows[2]["heat"] = None
    assert window(rows)["end_utc"] is None
    assert window(rows[::2])["start_utc"] is None
    rows[2]["heat"] = 0
    days = {"2025-04-01": rows}
    checks = sensitivity(days, [dict(day="2025-04-01", km=30, launch_utc="2025-04-01T16:15Z")])
    assert checks[6]["hits"] == 1 and checks[4]["days"] == 0
