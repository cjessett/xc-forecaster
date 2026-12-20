import pytest
from xc.forecast.replay import replay, verify


def test_replay_no_later_cycle_or_analysis():
    issue, valid = "2026-04-01T00:00Z", "2026-04-01T18:00Z"
    r = dict(source="GFS", issue_utc=issue, valid_utc=valid, available_utc="2026-04-01T03:36Z",
             level_hpa=850, unit="m/s", u=3, v=-2)
    assert replay([r], "GFS", issue, valid, "evening") is None
    p = replay([r], "GFS", issue, valid, "morning")
    assert p["corrected"]["u"] is None
    assert verify(p, dict(r, u=4), valid)["error"]["u"] == -1
    with pytest.raises(ValueError):
        replay([r], "analysis", issue, valid, "morning")
