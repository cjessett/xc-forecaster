from datetime import datetime
import json
import pytest

from xc.publish.outlook import KEYS, build, history, rank


def test_prior_seasons_only_for_ranking():
    data = history("HRRR")
    row = dict(data[-1],day="2026-12-20",issue="2026-12-20T06:00:00+00:00")
    report = rank("HRRR",row,data)
    assert report["days"] == 175
    assert all(m["km"] > 100 for m in report["exceptional"])
    future = dict(data[-1],day="2026-12-21",km=150)
    assert rank("HRRR",row,data+[future]) == report
    with pytest.raises(ValueError):
        rank("HRRR",dict(row,speed=float("nan")),data)


def test_pacific_days_and_independent_failure():
    def retrieve(source,day):
        if source=="HRRR":
            raise OSError("offline")
        assert day == "2026-12-23"
        return dict(day=day,issue="2026-12-20T00:00:00+00:00",
                    available="2026-12-20T05:00:00+00:00",valid="2026-12-23T18:00:00+00:00",
                    **dict.fromkeys(KEYS[source],1))
    result = build(datetime.fromisoformat("2026-12-21T01:00Z"),retrieve)
    a,b = result["cards"]
    assert a == dict(source="HRRR",day="2026-12-20",status="unavailable")
    assert b["status"] == "experimental" and b["days"] == 175
    assert 0 <= b["rank"] <= 100
    assert all(k not in json.dumps(result) for k in ("pilot","probability","flight_id","percentile"))


def test_future_issue_is_suppressed():
    def future(source,day):
        return dict(day=day,available="2026-12-20T16:01:00+00:00")
    assert all(c["status"]=="unavailable" for c in build(datetime.fromisoformat("2026-12-20T16:00Z"),future)["cards"])
