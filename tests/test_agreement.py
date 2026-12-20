import pytest
from xc.verification import agreement


def sample():
    v = {(k,i):(-2,0) for k in ("small","full","calendar") for i in range(6)}
    v["small",2] = (0,1)
    v["small",3] = (3,2)
    v["hrrr",0] = (-1,1)
    v["hrrr",1] = (2,1)
    return v


def test_availability_and_votes():
    values = sample()
    for offset in (1,2,3):
        prior = {key:v for key,v in values.items() if key[1]>=offset}
        assert agreement.combine(values,offset)==agreement.combine(prior,offset)
    with pytest.raises(ValueError):
        agreement.combine(values,14)
    morning = agreement.combine(values,0)
    assert morning["majority"][0]==0 and morning["confirm"][0]<0
    assert morning["local_mean"][0]==.5
    assert agreement.combine(values,1)["confirm"][0]==0
    assert agreement.combine(values,2)["recent"][0]==pytest.approx(4/6)


def test_rank_cutoff_including_ties(monkeypatch):
    monkeypatch.setattr(agreement,"scores",lambda *a: ([1,2,3,3,2,3,4],None))
    assert agreement.margins([{}]*4,[{}]*3,())==[(-2,2),(0,3),(0,4)]


def test_comparison_counts():
    labels = {f"{y}-01-{i+1:02d}":v for y in range(2024,2028)
              for i,v in enumerate([101,100,None]+[80]*9)}
    table = {d:sample() for d in labels}
    report = agreement.evaluate(labels,table,0)
    r = report["results"]["majority"]
    assert r["recall"]["n"]==4 and r["false"]==40 and r["unknown"]==4
    assert r["gained"]==4 and r["vs_prior"]["gained"]==0
    assert report["cells"]["110"]==dict(events=4,other=40,unknown=4)
