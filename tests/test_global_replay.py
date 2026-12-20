from datetime import timedelta
import pytest
from xc.forecast.global_replay import schedule, evaluate, obtain


def test_global_clock():
    for day, utc_hour in [("2026-03-11",15), ("2026-11-04",16)]:
        issue, lead, cutoff, valid = schedule(day,3)
        assert lead == 90 and valid == issue+timedelta(hours=lead)
        assert cutoff.hour == 8 and cutoff.astimezone(issue.tzinfo).hour == utc_hour
        assert valid.hour == 18


def test_late_global_runs_are_not_cached(tmp_path,monkeypatch):
    issue,_,cutoff,valid=schedule("2026-03-11",5)
    monkeypatch.setattr("xc.forecast.global_replay.gfs.fetch",lambda *a:dict(
        issue_utc=issue.isoformat(), source="GFS",valid_utc=valid.isoformat(),
        available_utc=(cutoff+timedelta(minutes=1)).isoformat()))
    assert obtain("GFS","2026-03-11",5,tmp_path) == "late_or_wrong_cycle"
    assert not list(tmp_path.iterdir())


def test_missing_training_history_only_permits_light_wind_comparison():
    rows=[dict(day=f"2026-02-{i:02}",speed=i,event=int(i in (1,11))) for i in range(1,13)]
    fold=evaluate(rows)[2]
    assert fold["light"] == 1 and "wind" not in fold
    with pytest.raises(ValueError):
        evaluate(rows*2)
