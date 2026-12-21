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
