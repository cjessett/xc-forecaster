from xc.verification.watch import choose, evaluate, flag


def test_threshold_budget_and_unknowns():
    assert not flag((75,100),75) and flag((76,100),75)
    prior = [((81,100),101)]*5+[((80,100),100)]*10+[((0,100),0)]*25
    assert choose(prior)==80
    assert choose(prior+[((99,100),None)]*100)==80
    assert choose(prior[:-1])==75
    assert choose([((100,100),101)]*5+[((100,100),100)]*35)==90


def test_selection_cannot_see_current_season():
    def row(i,y):
        return dict(day=f"{y}-{i//25+1:02d}-{i%25+1:02d}",km=120 if i%5==0 else 100,
                    speed=i%5,cooling=i%4,cooling_500=i%3,mean_flow=2,flow_spread=1,temp_spread=1)
    reference = [row(i,2023) for i in range(45)]
    data = [row(i,y) for y in range(2024,2028) for i in range(45)]
    labels = {r["day"]:r["km"] for r in data}
    rows = {i:{r["day"]:r for r in data} for i in (2,3)}
    report = evaluate(labels,rows,reference,ensemble=True)
    assert report["cuts"][2024]["base"]==75
    assert report["results"]["base"]["recall"]["total"]==36
    assert report["results"]["base"]==report["results"]["joint"]
    changed = {d:(None if d.startswith("2027") else km) for d,km in labels.items()}
    assert evaluate(changed,rows,reference,ensemble=True)["cuts"]==report["cuts"]


def test_matched_late_index():
    import pytest
    from xc.verification.watch import check_coverage
    day = "2024-04-18"
    assert check_coverage(2,{day},set(),{day:None})=={day}
    with pytest.raises(ValueError):
        check_coverage(2,{day},set(),{day:100})
    with pytest.raises(ValueError):
        check_coverage(3,{day},set(),{day:None})
    with pytest.raises(ValueError):
        check_coverage(2,{"2025-01-01"},set(),{})
