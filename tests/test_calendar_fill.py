import pytest

from xc.forecast import calendar_fill as fill


def test_calendar():
    days = list(fill.calendar())
    assert len(days) == len(set(days)) == 803
    assert "2024-02-29" in days and "2024-06-01" not in days


def test_pilot_stops_and_resumes(tmp_path, monkeypatch):
    days = list(fill.calendar())[:12]

    def verify(path, source):
        if path.read_text() == 'null':
            raise ValueError("late")

    monkeypatch.setattr(fill, "read_issue", verify)
    report = fill.fill(tmp_path, lambda s,d: None if s == "GFS" and d == days[1] else {}, days)
    assert report["HRRR"]["added"] == 10
    assert report["GFS"]["remaining"] == 3
    assert report["GFS"]["failures"] == {days[1]: "late"}
    calls = []

    def fetch(s, d):
        calls.append((s, d))
        return {}

    report = fill.fill(tmp_path, fetch, days)
    assert len(set(calls)) == len(calls) == 5
    assert all(not r["remaining"] for r in report.values())
    fill.fill(tmp_path, fetch, days)
    assert len(calls) == 5
    with pytest.raises(ValueError, match="duplicate"):
        fill.fill(tmp_path, fetch, days+days)
