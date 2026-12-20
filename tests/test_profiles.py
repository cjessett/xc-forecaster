import pytest
from xc.forecast.profiles import LEVELS, features, spans, slot


def test_profile():
    day = "2024-01-10"
    issue, _, cutoff, url = slot("HRRR",day,False)
    v = dict(terrain=950,surface=290,rh850=40,rh700=60,solar=500,heat=190)
    for i,p in enumerate(LEVELS):
        v[f"z{p}"] = 750+i*400
        v[f"t{p}"] = (260,288,289,285,283,280)[i]
    row = dict(url=url,available=cutoff.isoformat(),values=v)
    f = features("HRRR",day,row)
    assert f["inversion"] == 1 and f["base_agl"] == 200
    assert f["upper_lapse"] == 7.5
    v["t850"] = 287
    assert features("HRRR",day,row)["base_agl"] == 0
    v["z850"] = 900
    with pytest.raises(ValueError,match="heights"):
        features("HRRR",day,row)
    row["available"] = "2024-01-10T16:01:00+00:00"
    with pytest.raises(ValueError,match="invalid profile"):
        features("HRRR",day,row)


def test_index():
    with pytest.raises(ValueError,match="incomplete"):
        spans("")
    with pytest.raises(ValueError,match="ambiguous"):
        spans("1:0:d:TMP:850 mb:\n2:250:d:TMP:850 mb:\n3:350:d:")
