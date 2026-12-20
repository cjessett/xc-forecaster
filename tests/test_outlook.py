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
    from xc.publish.outlook import timing
    def retrieve(source,day,offset):
        if source=="HRRR" and offset==0:
            raise OSError("offline")
        issue, _, cutoff, valid = timing(source,day,offset)
        return dict(day=day,issue=issue.isoformat(),available=cutoff.isoformat(),valid=valid.isoformat(),
                    **dict.fromkeys(KEYS[source],1))
    result = build(datetime.fromisoformat("2026-12-21T01:00Z"),retrieve)
    cards = result["cards"]
    assert len(cards)==18
    assert cards[0] == dict(source="HRRR",offset=0,day="2026-12-20",status="unavailable")
    assert cards[2]["source"]=="HRRR" and cards[2]["day"]=="2026-12-21"
    assert cards[-1]["day"]=="2027-01-04"
    assert all(c["status"]=="experimental" and c["days"]==175 for c in cards[1:])
    assert all(k not in json.dumps(result) for k in ("pilot","probability","flight_id","percentile"))


@pytest.mark.parametrize("day,hours", [("2026-03-08",36),("2026-11-01",37)])
def test_dst_and_outer_lead(day,hours):
    from xc.publish.outlook import timing
    from xc.forecast.synoptic import slot
    from xc.analysis.v1 import PACIFIC
    issue,lead,cutoff,valid = timing("HRRR",day,1)
    assert lead==hours and valid.astimezone(PACIFIC).hour==11
    assert cutoff.astimezone(PACIFIC).hour==8
    assert slot("GFS",day,False,15)[3].endswith("f378")
    assert slot("GFS",day,True,15)[3].endswith("f375")
    with pytest.raises(ValueError):
        timing("HRRR",day,2)
    with pytest.raises(ValueError):
        timing("GFS",day,16)


def test_future_issue_is_suppressed():
    from xc.publish.outlook import timing
    def future(source,day,offset):
        issue,_,_,valid = timing(source,day,offset)
        return dict(day=day,issue=issue.isoformat(),valid=valid.isoformat(),available="2026-12-20T16:01:00+00:00")
    assert all(c["status"]=="unavailable" for c in build(datetime.fromisoformat("2026-12-20T16:00Z"),future)["cards"])
