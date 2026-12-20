import pytest

from xc.analysis.x2 import daytime_change, project, route_summary, shear


def wind(u, v):
    return dict(wind_u=u, wind_v=v)


def test_cardinal_bearings():
    assert project(3, 4, 90) == pytest.approx((3, 4))
    assert project(3, 4, 0) == pytest.approx((4, -3))
    assert project(None, 4, 90) == (None, None)


def test_shear_and_direction_change():
    column = {4000: wind(3, 0), 5000: wind(0, 4)}
    assert shear(column) == pytest.approx(5 / 0.3048)
    assert shear(column, 3000, 4000) is None
    assert daytime_change({9: wind(4, 0), 15: wind(-4, 0)})["magnitude"] == 8
    assert daytime_change({9: wind(4, 0)}) is None


def test_opposite_legs_and_missing_pass():
    points = {k: dict(ridge_bearing_deg=90) for k in ("a", "pass", "b")}
    readings = {"a": {5000: wind(-3, 1)}, "pass": {5000: wind(6, 0)}, "b": {5000: wind(2, 4)}}
    full = route_summary(points, readings)
    assert full["route"] == pytest.approx(dict(east_headwind=3, west_headwind=6, max_crosswind=4))
    del readings["pass"]
    partial = route_summary(points, readings)
    assert partial["route"] is None and partial["missing"] == ["pass"]
    assert partial["coverage"] == pytest.approx(2/3)
    assert partial["observed"]["west_headwind"] == pytest.approx(2)
    assert route_summary(points, {})["observed"] is None
