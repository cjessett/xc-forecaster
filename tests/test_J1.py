import json
from datetime import UTC, datetime, timedelta

import pytest

from xc.pipeline.sample import sample
from xc.weather.surface import FIELDS


def inputs(folder):
    flight = dict(at="2026-12-07T01:00:00Z", launch="Skyport", km=42.5,
                  routeType="FAI_TRIANGLE", pilot="Private", link="https://example.org/a")
    days = {"2026-12-06": dict(checked=1, flights=[flight])}
    (folder / "history-2026.json").write_text(json.dumps(days))
    (folder / "flights.json").write_text(json.dumps(dict(days=days)))
    return [dict(point_id="santa_barbara", source="hrrr_sfc_anl", variable=variable,
                 value=500, valid_utc=(datetime(2026, 12, day, 13, tzinfo=UTC)
                                       + timedelta(hours=h)).isoformat())
            for day in (5, 6) for h in range(14) for variable in FIELDS.values()]


def test_same_pipeline_keeps_weather_only_dates_and_deduplicates(tmp_path):
    weather = inputs(tmp_path)
    output = sample(tmp_path, weather, b"synthetic")
    empty, active = output["days"]
    assert empty["regional"] is None
    assert len(empty["hours"]) == len(active["hours"]) == 14
    assert active["before"] == active["regional"]["n_flights"] == 1
    assert active["regional"]["best_triangle_km"] == 42.5
    assert active["hours"][-1]["hour"] == 18
    assert active["hours"][-1]["top_m_msl"] == 1000
    assert "Private" not in json.dumps(output)


def test_reject_missing_or_duplicate_weather(tmp_path):
    weather = inputs(tmp_path)
    with pytest.raises(ValueError, match="incomplete"):
        sample(tmp_path, weather[:-1], b"synthetic")
    with pytest.raises(ValueError, match="duplicate"):
        sample(tmp_path, weather + weather[:1], b"synthetic")
