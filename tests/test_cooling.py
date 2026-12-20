from datetime import timedelta
import pytest
from xc.forecast.cooling import minima, motion, plan, spans, validate


def test_moving_minimum_and_boundary():
    grid = {(34+i/2,-123+j/2):5650 for i in range(-2,3) for j in range(-2,3)}
    grid[34,-123] = 5600
    grid[33,-124] = 5500
    assert minima(grid) == [(34,-123,5600)]
    assert motion([(34,-122,5600)], minima(grid)) > 0
    assert motion([], minima(grid)) is None
    assert motion([(34,-122,5600)],[(34,-135,5600)]) is None
    grid[34,-122.5] = 5600
    assert not minima(grid)


def test_same_issue_and_pressure_ranges():
    day = "2026-03-08"
    issue, valid, cutoff, url = plan(day,24)
    assert valid-issue == timedelta(hours=66)
    assert url.endswith("f066")
    row = dict(url=url,available=cutoff.isoformat(),t500=248,t700=269)
    validate(day,24,row)
    with pytest.raises(ValueError):
        validate(day,12,row)
    with pytest.raises(ValueError):
        validate(day,24,dict(row,available=(cutoff+timedelta(seconds=1)).isoformat()))
    lines = "1:0:d:TMP:500 mb:\n2:9:d:HGT:500 mb:\n3:14:d:TMP:700 mb:\n4:22:d:TMP:850 mb:"
    assert spans(lines,0) == dict(z=(9,13),t700=(14,21))
    assert spans(lines,24) == dict(t500=(0,8),t700=(14,21))
