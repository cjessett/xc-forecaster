import pytest
from xc.verification.leads import assess


def test_offset_does_not_refit_or_create_fresh_events():
    reference = [dict(day=f"2023-{i//25+1:02d}-{i%25+1:02d}",km=110 if i%4==0 else 60,
                      speed=i%4) for i in range(45)]
    test = [dict(day="2024-02-02",km=100,speed=1),dict(day="2024-02-03",km=None,speed=0)]
    methods = dict(calendar=(),live=("speed",))
    report = assess(reference,test,methods,shortlist=False)
    assert report["negative"]==report["unknown"]==1
    assert report["results"]["live"]["recall"] is None
    assert report["results"]["live"]["top"] is None
    assert report==assess(reference+test,test,methods,shortlist=False)
    with pytest.raises(ValueError,match="overlaps"):
        assess(reference,[dict(test[0],issue="2023-01-01")],methods,shortlist=False)
    with pytest.raises(ValueError,match="duplicate"):
        assess(reference,test+test,methods)
