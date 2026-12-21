from datetime import datetime
from xc.publish import guidance
from xc.publish.outlook import timing


def test_first_qualifying_launch_is_any_route_in_local_time():
    date = "2025-12-01"
    flights = [dict(day=date,site="VOR",pilot_id=i,route=route,km=km,launch_utc=date+time) for i,(route,km,time)
               in enumerate([("triangle",19,"T17:45Z"),("free",20,"T18:15Z"),("triangle",100,"T19:30Z")])]
    dist,launch = guidance.samples([dict(day=date)],flights,2026)
    assert [r["km"] for r in dist]==[19,100]
    assert launch[0]["km"]==615
    assert not guidance.samples([dict(day=date)],flights[:1],2026)[1]


def test_vote_window_and_missing_sources(monkeypatch):
    day = "2026-12-20"
    now = datetime.fromisoformat("2026-12-20T18:00Z")
    def fetch(source,day,lead):
        issue,_,cutoff,valid = timing(source,day,lead)
        return dict(day=day,issue=issue.isoformat(),available=cutoff.isoformat(),
                    valid=valid.isoformat(),flag=lead==3 or source=="HRRR")
    monkeypatch.setattr(guidance,"margins",lambda train,rows,keys:[(0 if rows[0]["flag"] else -1,1)])
    current = {("HRRR",day):fetch("HRRR",day,0)}
    s = guidance.signals(day,0,current,fetch,now)
    assert s["watch"] and s["agreement"]==2
    assert guidance.signals(day,0,{},fetch,now)["agreement"] is None
    assert guidance.signals(day,4,{},fetch,now) is None
    late = fetch("GFS",day,3)
    late["available"] = now.isoformat()
    assert guidance.signals(day,3,{("GFS",day):late},fetch,now)["watch"] is None
    assert guidance.signals(day,3,{("GFS",day):fetch("GFS",day,3)},fetch,now)["watch"]
    monkeypatch.setattr(guidance,"margins",lambda *args:[(float("nan"),1)])
    assert guidance.signals(day,0,current,fetch,now)["watch"] is None


def test_estimates_no_unsupported_values():
    row = dict(day="2026-12-20")
    assert guidance.estimate((None,None,[0,0]),row)=={}
    pred = guidance.estimate((lambda r,a:[12,a,111],lambda r:[599,625,650],[80,70]),row)
    assert pred["triangle"]["km"]==[12,90,111]
    assert pred["launch"]["minutes"]==[600,630,645]
