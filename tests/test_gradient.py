import pytest
from xc.forecast.gradient import spans, evaluate


def test_no_invented_levels():
    lines = ["TMP:850 mb","TMP:900 mb","UGRD:900 mb","VGRD:900 mb","TMP:surface"]
    index = "\n".join(f"{i}:{i*12}:d:{k}:90 hour fcst:" for i,k in enumerate(lines))
    assert spans(index)[900,"VGRD"] == (36,47)
    with pytest.raises(ValueError):
        spans(index.split("\n",1)[1])


def test_no_fit_without_prior_dates():
    rows = [dict(day=f"2026-02-{i:02}",event=i%2) for i in range(1,21)]
    assert evaluate(rows)[2] == dict(year=2026,days=20,events=10)
    with pytest.raises(ValueError):
        evaluate(rows*2)
