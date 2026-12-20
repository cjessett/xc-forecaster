import pytest
from xc.forecast.depth import POINTS, SITES, features, requests, spans


def test_accumulation():
    index = "1:0:d:APCP:surface:78-84 hour acc fcst:\n2:140:d:APCP:surface:0-84 hour acc fcst:\n3:230:d:x:y:"
    assert spans(index,{"APCP":"surface"},84)=={"APCP":(0,139)}
    with pytest.raises(ValueError):
        spans(index,{"APCP":"surface"},6)


@pytest.mark.parametrize("source",["HRRR","GFS"])
def test_depth(source):
    day = "2025-03-09"
    rows = []
    for (_,valid,cutoff,url),fields in requests(source,day):
        rows.append(dict(url=url,available=cutoff.isoformat(),values=dict.fromkeys(fields,0)))
    assert valid.hour==12
    rows[1]["values"]["HPBL"] = 600
    for k in ("UGRD","VGRD"):
        rows[2]["values"][k] = [(POINTS[p]["longitude"],1) for p in SITES]
    x = features(source,day,rows)
    assert x["growth"]==600 and x["persistence"]==-600 and x["along_peak"]>0
    rows[0]["available"]="2025-03-09T15:01:00+00:00"
    with pytest.raises(ValueError):
        features(source,day,rows)
