from datetime import date, timedelta
from xc.verification.cooling import alternatives, tracks
from xc.verification.synoptic import evaluate


def test_unknown_and_unmatched_are_separate():
    data = [dict(day="2024-01-01", km=None, matched=1, approach=2),
            dict(day="2024-01-02", km=100, matched=1, approach=-1),
            dict(day="2024-01-03", km=101, matched=0, approach=0)]
    assert tracks(data) == dict(events=dict(days=1,matched=0,approaching=0),
                                others=dict(days=1,matched=1,approaching=0),
                                unknown=dict(days=1,matched=1,approaching=1))


def test_identical_fixed_budget_with_constant_additions():
    methods = alternatives()
    keys = {k for fields,_ in methods.values() for k in fields}
    rows = [dict(day=str(date(year,1,1)+timedelta(days=i)),km=105 if i%4==0 else 90,
                 **dict.fromkeys(keys,1)) for year in range(2023,2028)
            for i in range(40 if year==2023 else 12)]
    results = evaluate(rows,(),variants=methods)["results"]
    assert len(results) == 11
    assert {r["top"] for r in results.values()} == {12}
    assert all(r["gain"][0]["delta"] == 0 for r in results.values())
