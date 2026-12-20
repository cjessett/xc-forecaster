import pytest

from xc.forecast import triangle_replay as replay


def test_dst():
    for day, lead in (("2026-03-08",12), ("2026-11-01",13)):
        issue, actual, cutoff = replay.cycle(day)
        assert lead == actual and issue.hour == 6 and cutoff.hour == 6+lead-3


def test_missing_and_unknown(monkeypatch):
    history = [dict(day=f"2026-02-0{i}",km=km) for i,km in enumerate([None,100,110,130],1)]
    runs = {r["day"]: dict(day=r["day"]) for r in history[:3]}
    monkeypatch.setattr(replay, "score", lambda *a: [90,91])
    result = replay.evaluate(history,runs)[2]
    assert (result["days"],result["verified"],result["events"],result["scored_events"]) == (3,2,2,1)
    assert result["issued"]["hits"] == result["issued"]["false_alerts"] == 1
    runs["2026-02-02"]["day"] = "2026-02-01"
    with pytest.raises(ValueError):
        replay.evaluate(history,runs)
