import pytest
from xc.forecast.members import features, plan, span


def test_members():
    day = "2024-01-03"
    issue,_,cutoff,url = plan(day,3,"geavg")
    row = dict(template=url.replace("geavg","gepNN"),
               winds=[[i,cutoff.isoformat(),3 if i<=21 else 6] for i in range(1,31)])
    assert features(day,3,row)==dict(light=.7,strong=.3)
    with pytest.raises(ValueError):
        features(day,2,row)
    row["winds"][0][1] = "2024-01-03T18:00:00+00:00"
    with pytest.raises(ValueError):
        features(day,3,row)
    row["winds"].pop()
    with pytest.raises(ValueError):
        features(day,3,row)


def test_wind_pair():
    idx = "1:10:d:UGRD:850 mb:\n2:40:d:VGRD:850 mb:\n3:90:d:HGT:500 mb:"
    assert span(idx)==((10,89),30)
    with pytest.raises(ValueError):
        span(idx.replace("UGRD","HGT"))


def test_match_both_leads_and_keep_day_three_training_independent():
    from xc.verification.members import matched
    labels = {"a":100,"b":101,"c":None,"d":110}
    reference = [dict(day=d,km=v) for d,v in labels.items() if v is not None]
    inputs = {("GFS",i):{"d":dict(day="d")} for i in (2,3)}
    cache = {3:{"b":{},"d":{"light":.3}},2:{"d":{"light":.5}}}
    held,rows,train,report = matched(labels,inputs,reference,cache)
    assert held=={"d":110}
    assert rows[2]["d"]["light"]==.5 and train[-1]["light"]==.3
    assert [r["day"] for r in train]==["b","d"]
    assert report["excluded"]==dict(event=1,unknown=1,negative=1)
    assert report["excluded_reference"]==1
    cache[2]["e"] = {}
    with pytest.raises(ValueError):
        matched(labels,inputs,reference,cache)
    with pytest.raises(ValueError):
        matched(dict(labels,e=0,f=1),inputs,reference,{3:{},2:{}})


def test_constant_member_features_reproduce_both_baselines():
    from xc.verification.watch import evaluate
    def row(year,i):
        return dict(day=f"{year}-{1+i//25:02d}-{1+i%25:02d}",km=110 if i%5==0 else 100,
                    speed=i%5,cooling=i%4,cooling_500=i%3,light=.2,strong=.1)
    reference = [row(2023,i) for i in range(45)]
    data = [row(y,i) for y in range(2024,2028) for i in range(12)]
    labels = {r["day"]:r["km"] for r in data}
    rows = {i:{r["day"]:r for r in data} for i in (3,2)}
    results = evaluate(labels,rows,reference,members=True)["results"]
    assert results["base"]==results["members"]
    assert results["members_adaptive"]["vs_adaptive"]["recall"]["interval"]==[0,0]
    for key in ("recall","false","unknown"):
        assert results["adaptive"][key]==results["members_adaptive"][key]
