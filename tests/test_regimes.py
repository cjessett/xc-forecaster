import pytest
from xc.verification.regimes import GROUPS, compare, transform


@pytest.mark.parametrize("source,key",[("HRRR","ridge_lapse"),("GFS","cooling")])
def test_fold_medians_ties_and_invariance(source,key):
    train = [{"speed":s,key:d} for s,d in [(1,3),(3,7)]]
    test = [{"speed":s,key:d} for s,d in [(1,5),(1,4),(2,6),(4,4)]]
    _,rows = transform(source,train,test)
    assert [r["group"] for r in rows]==list(GROUPS)
    assert all(sum(r[k] for k in GROUPS)==1 for r in rows)
    assert rows[-1]["interaction"]==-2 and rows[-1]["wind_excess"]==2
    assert transform(source,train,test+[{"speed":100,key:100}])[1][:-1]==rows
    assert "group" not in test[0]
    with pytest.raises(ValueError):
        transform(source,train,[{"speed":float("nan"),key:0}])


def test_accounting_and_unknowns():
    def row(i,year):
        return dict(day=f"{year}-{1+i//25:02d}-{i%25+1:02d}",speed=i%5,cooling=i%7,
                    east=1,north=1,cooling_500=1,change=0,km=110 if i%4==0 else 100)
    train = [row(i,2023) for i in range(45)]
    test = [row(i,2024) for i in range(14)]
    test[-1]["km"] = None
    report = compare("GFS",train,test)
    assert (report["events"],report["negative"],report["unknown"])==(4,9,1)
    assert sum(sum(c.values()) for c in report["cells"].values())==14
    results = report["results"]
    for method in ("groups","slopes"):
        r = results[method]
        assert r["recall"]["n"]==results["small"]["recall"]["n"]+r["recovered"]-r["lost"]
    fold = report["folds"][2024]
    assert sum(fold["events"].values())==4 and sum(fold["recorded"].values())==13
    assert fold["hits"]["slopes"]==results["slopes"]["recall"]["n"]
