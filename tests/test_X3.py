from xc.analysis.x3 import analyze


def records(year):
    return [dict(day=f"{year}-01-{i:02}", depth_m=i*100, solar_mj_m2=i,
                 shear_ms_km=31-i, abs_along_ms=31-i, triangle_km=110 if i > 15 else 30)
            for i in range(1, 31)]


def test_future_and_same_season_do_not_move_prior_ranks():
    a, b, c = map(records, [2023, 2024, 2025])
    result = analyze(a + b)
    assert analyze(a + b + c)["ranks"][:60] == result["ranks"]
    assert analyze(a + b[:1])["ranks"][-1] == result["ranks"][30]
    assert result["ranks"][0]["atmosphere_percentile"] is None
    assert result["ranks"][-1]["month_percentile"] > 95
    assert result["comparison"]["improved"]
    assert result["comparison"]["evaluated_days"] == 30
    assert result["contrasts"][0]["difference"]["depth_m"] == 1500


def test_missing_outcomes_do_not_bias_weather_population():
    rows = records(2023) + records(2024)
    expected = analyze(rows)["ranks"]
    for r in rows:
        r["triangle_km"] = None
    result = analyze(rows)
    assert result["ranks"] == expected
    assert not result["contrasts"]
    assert result["comparison"]["improved"] is None
    rows[-1]["depth_m"] = None
    missing = analyze(rows)
    assert missing["excluded_days"] == 1
    assert missing["ranks"][-1]["atmosphere_percentile"] is None


def test_weather_day_keeps_missing_pressure_and_no_record_separate():
    from datetime import UTC, datetime, timedelta
    from xc.analysis.x3 import daily

    start = datetime(2026, 12, 6, 13, tzinfo=UTC)
    point = dict(point_id="test", latitude=34.49, longitude=-119.7, ridge_bearing_deg=90)
    rows = [dict(valid_utc=(start + timedelta(hours=i)).isoformat(), point_id="test",
                 variable=key, value=value)
            for i in range(14)
            for key, value in {"boundary_layer_depth": i*100, "shortwave_radiation": 100}.items()]
    summary = daily(rows, [], point)
    assert summary["depth_m"] == 1000
    assert summary["solar_mj_m2"] > 0
    assert summary["triangle_km"] is None
    assert summary["shear_ms_km"] is None
    assert analyze([summary])["excluded_days"] == 1
