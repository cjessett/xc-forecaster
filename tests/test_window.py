from datetime import timedelta
import pytest

from xc.analysis.v1 import PACIFIC
from xc.forecast.window import POINTS, features, global_ranges, plan, validate


@pytest.mark.parametrize("day", ["2024-03-10", "2024-11-03"])
@pytest.mark.parametrize("source", ["HRRR", "GFS"])
def test_issued_window(day, source):
    for late in (False, True):
        issue, valid, cutoff, url = plan(source, day, late)
        assert cutoff.astimezone(PACIFIC).hour == 8
        if source == "HRRR":
            assert valid.astimezone(PACIFIC).hour == (15 if late else 9)
        else:
            assert valid-issue == timedelta(hours=96 if late else 87)
        row = dict(source=source, issue=issue.isoformat(), valid=valid.isoformat(), url=url,
                   speeds=dict.fromkeys(POINTS, 4), stability=5, available=cutoff.isoformat())
        validate(row, source, day, late)
        for change in [dict(available=(cutoff+timedelta(seconds=1)).isoformat()),
                       dict(speeds={}), dict(stability=None), dict(valid=issue.isoformat())]:
            with pytest.raises(ValueError):
                validate(row | change, source, day, late)


def test_window_changes_and_pressure_levels():
    a = dict(stability=5, speeds=dict.fromkeys(POINTS, 2))
    b = dict(stability=4, speeds=dict.fromkeys(POINTS, 5))
    assert features(dict(source="HRRR", ridge_lapse=8), a, b) == dict(
        rise=3, floor=4, strengthening=3, peak=5, coast=5)
    index = "1:0:d:TMP:900 mb:\n2:5:d:TMP:850 mb:\n3:10:d:UGRD:850 mb:\n4:20:d:VGRD:850 mb:\n5:30:d:HGT:800 mb:"
    assert global_ranges(index)[850,"VGRD"] == (20,29)
    with pytest.raises(ValueError):
        global_ranges(index.split("\n", 1)[1])
