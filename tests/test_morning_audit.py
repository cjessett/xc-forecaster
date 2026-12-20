import pytest
from xc.verification.morning import paired, fraction, check, FIELDS


def test_paired_weeks_and_small_samples():
    cases = [("2026-12-05", True, False), ("2026-12-06", True, False)]
    assert paired(cases) is None
    result = paired(cases+[("2026-12-07",False,True)])
    assert result["weeks"] == 2 and result["delta"] == pytest.approx(1/3)
    assert result["interval"] == [-1,1]
    assert fraction(0,0) is None
    assert fraction(1,1)["interval"][0] < .3


def test_mismatched_archive():
    r = dict(day="2026-12-06", source="HRRR", issue_utc="2026-12-06T06:00Z",
             valid_utc="2026-12-06T19:00Z", cutoff_utc="2026-12-06T16:00Z",
             available_utc="2026-12-06T07:00Z", **dict.fromkeys(FIELDS,1))
    check(r["day"], r)
    with pytest.raises(ValueError):
        check(r["day"], dict(r, available_utc="2026-12-06T16:01Z"))


def test_aggregation_keeps_missing_separate(monkeypatch):
    from xc.verification import morning
    days = [f"2026-12-0{i}" for i in range(1, 5)]
    history = [dict(day=d, km=k, **dict.fromkeys(FIELDS, 1))
               for d, k in zip(days, (None, 100, 110, 115))]
    profiles = {d:dict(day=d, source="HRRR", issue_utc=d+"T06:00Z", valid_utc=d+"T19:00Z",
                        cutoff_utc=d+"T16:00Z", available_utc=d+"T07:00Z",
                        **dict.fromkeys(FIELDS,2)) for d in days[1:3]}
    monkeypatch.setattr(morning,"score",lambda *args: [90,99])
    result = morning.audit(history, profiles)
    assert result["missing"] == result["missed_coverage_events"] == 1
    assert result["metrics"]["issued"]["recall"]["value"] == 1
    assert result["metrics"]["issued"]["precision"]["value"] == .5
    assert result["errors"]["speed"] == {"bias":1, "mae":1}
