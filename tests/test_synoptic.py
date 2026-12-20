from datetime import timedelta
import pytest
from xc.forecast.synoptic import SITES, contrasts, slot, spans


@pytest.mark.parametrize("source", ["HRRR","GFS"])
def test_synoptic_contrasts(source):
    day = "2025-03-09"
    pair = []
    for early in (0,1):
        _, valid, cutoff, url = slot(source,day,early)
        assert valid == slot(source,day,0)[1]-timedelta(hours=3*early)
        pair.append(dict(url=url,available=cutoff.isoformat(), z=[5600+early]*len(SITES),
                         t=[250+early]*len(SITES),p=[101000]*len(SITES)))
    pair[0]["z"][1] -= 15
    pair[0]["p"][6] += 92
    assert contrasts(source,day,pair) == dict(height_fall=1,cooling_500=1,offshore=15,closure=15,gradient=1)
    with pytest.raises(ValueError):
        contrasts(source,day,pair[::-1])
    pair[1]["available"] = (cutoff+timedelta(seconds=1)).isoformat()
    with pytest.raises(ValueError):
        contrasts(source,day,pair)


def test_pressure_selection():
    text = "1:0:d:PRMSL:mean sea level:\n2:5:d:TMP:500 mb:\n3:10:d:HGT:500 mb:\n4:20:d:TMP:850 mb:"
    assert spans(text,"GFS",False)["p"] == (0,4)
    assert set(spans(text,"HRRR",True)) == {"z","t"}
    with pytest.raises(ValueError):
        spans(text,"HRRR",False)
