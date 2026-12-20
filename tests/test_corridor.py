import pytest

from xc.analysis.corridor import HOURS, metrics, extract
from xc.weather.points import load_points


def inputs():
    points = {k: {"ridge_bearing_deg": 90} for k in load_points()[0]}
    winds = {h: {k: dict(wind_u=0.44704 * (3 if h != 15 else -5), wind_v=0)
                 for k in points} for h in HOURS}
    return points, winds


def test_favorable_reversal_and_adverse_legs():
    points, winds = inputs()
    result = metrics(points, winds)
    assert result["shift"] == pytest.approx(8)
    assert result["worst_leg"] == 0
    winds[11], winds[15] = winds[15], winds[11]
    result = metrics(points, winds)
    assert result["outbound"] == pytest.approx(5)
    assert result["return"] == pytest.approx(3)
    assert result["shift"] == pytest.approx(-8)


def test_missing_and_calm_are_distinct():
    points, winds = inputs()
    winds[15]["fillmore"]["wind_u"] = None
    assert metrics(points, winds) is None
    winds[15]["fillmore"]["wind_u"] = 0
    assert metrics(points, winds)["east15"] == pytest.approx(2.5)


def test_coastal_extension_excludes_baseline_point():
    points, winds = inputs()
    winds[15]["santa_barbara"]["wind_u"] = 0
    result = metrics(points, winds)
    assert result["sb15"] == 0
    assert result["coast15"] == pytest.approx(5)


def test_wrong_local_hour():
    extra = {"sb": {"9": {"valid_utc": "2026-12-06T18:00Z", "levels": {"5000": {}}}}}
    with pytest.raises(ValueError, match="misaligned"):
        extract("2026-12-06", {}, extra, {"sb": {}})
