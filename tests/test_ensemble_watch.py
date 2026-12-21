import pytest
from xc.forecast.ensemble_watch import KINDS, features, plan, spans


def test_ensemble_alignment():
    day = "2025-01-02"
    rows = {}
    for k in KINDS:
        _,_,cutoff,url = plan(day,3,k)
        rows[k] = dict(url=url,available=cutoff.isoformat(),values=dict(UGRD=3,VGRD=4,TMP=1))
    assert features(day,3,rows)==dict(mean_flow=5,flow_spread=5,temp_spread=1)
    with pytest.raises(ValueError):
        features(day,2,rows)
    rows["gespr"]["values"]["TMP"] = -1
    with pytest.raises(ValueError):
        features(day,3,rows)
    rows["gespr"]["values"]["TMP"] = 1
    rows["gespr"]["available"] = "2025-01-02T10:00:00+00:00"
    with pytest.raises(ValueError):
        features(day,3,rows)


def test_ensemble_index():
    lines = [f"1:{i*20}:d:{k}:850 mb:90 hour fcst:ens mean" for i,k in enumerate(("TMP","UGRD","VGRD","HGT"))]
    assert spans("\n".join(lines),"geavg")["TMP"]==(0,19)
    with pytest.raises(ValueError):
        spans("\n".join(lines),"gespr")
