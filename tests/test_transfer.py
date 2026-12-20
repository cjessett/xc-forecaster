from datetime import date,timedelta
from xc.verification.transfer import reference,evaluate


def test_sample_independent_of_outcomes():
    rows=[dict(day=str(date(2024,1,1)+timedelta(days=i)),km=None) for i in range(100)]
    sample=reference(rows)
    assert len(sample)==10
    assert sample==reference([dict(r,km=125) for r in reversed(rows)])
    assert evaluate(rows,{})[0]["sampled_eligible"]==10


def test_missing_events_do_not_become_negatives():
    rows=[dict(day="2026-12-06",km=144),dict(day="2026-12-07",km=25)]
    fold=evaluate(rows,{})[-1]
    assert fold["missing_events"]==1 and fold["events"]==0 and "forecast_fit" not in fold
