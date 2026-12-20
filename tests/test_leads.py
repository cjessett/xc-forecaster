import pytest
from xc.forecast import leads


def test_frozen_leads():
    cohort = leads.days()
    assert len(cohort)==207 and not set(cohort).intersection(leads.FRESH)
    assert sum(map(len,leads.OFFSETS.values()))==18
    assert leads.timing("GFS","2026-12-16",15)[1]==378


def test_cutoff():
    day = "2026-12-16"
    issue,_,cutoff,valid = leads.timing("HRRR",day,1)
    row = dict.fromkeys(leads.KEYS["HRRR"],0)
    row.update(day=day,issue=issue.isoformat(),valid=valid.isoformat(),available=cutoff.isoformat())
    leads.validate(row,"HRRR",day,1)
    with pytest.raises(ValueError):
        leads.validate(row,"HRRR",day,0)
    row["available"] = valid.isoformat()
    with pytest.raises(ValueError):
        leads.validate(row,"HRRR",day,1)


def test_global_differences(monkeypatch,tmp_path):
    day = "2025-01-03"
    issue = leads.timing("GFS",day,15)[0]
    index = [f"1:{i}:d:{name}:{p} mb:" for i,(name,p) in enumerate(
        [(k,p) for k in leads.PARAMS for p in (850,900)]+[("TMP",500),("X",100)])]
    monkeypatch.setattr(leads,"retry",lambda *args: ("\n".join(index).encode(),issue))
    monkeypatch.setattr(leads,"point",lambda d,t,v,k,p: int(p[:3])-v.hour)
    r = leads.global_row(day,15,tmp_path)
    assert r["cooling_500"]==3 and r["cooling"]==50
    assert r["change"]==pytest.approx(50*2**.5)
