import pytest

from xc.analysis.factors import _fit, evaluate, matched


def test_matched_ignores_unmatched_and_missing():
    rows = [dict(day="2021-01-01", event=1, x=5), dict(day="2021-01-02", event=0, x=2),
            dict(day="2021-01-03", event=0, x=None), dict(day="2020-01-04", event=0, x=100)]
    result = matched(rows, "x", 99)
    assert result["delta"] == 3
    assert result["ordinary"] == result["events"] == 1
    assert result["p"] == 1
    assert matched(rows[-1:], "x") is None


def test_future_rows_cannot_change_earlier_fits():
    def year(y):
        return [dict(day=f"{y}-{m:02}-{i:02}", x=i, z=m, event=int(i >= 5))
                for m in range(1, 7) for i in range(1, 6)]
    early = year(2021) + year(2022) + year(2023)
    models = {"calendar": ([], False), "product": (["x", "z"], True)}
    prior = evaluate(early, models)
    assert prior["folds"] == evaluate(early + year(2024), models)["folds"][:1]
    assert prior["brier"]["product"] < prior["brier"]["calendar"]
    assert _fit(early, early[:1], ["x"]) == _fit(early, early[:1] + [dict(early[0], x=9999)], ["x"])[:1]


def test_intercept_handles_constant_predictors():
    rows = [dict(day="2020-10-01", x=1, event=int(i==0)) for i in range(10)]
    assert _fit(rows, rows[:1], ["x"])[0] == pytest.approx(.1)


def test_wind_delta_uses_local_hour_and_preserves_missing(monkeypatch):
    from xc.analysis import factors

    monkeypatch.setattr(factors, "daily", lambda *args: dict(depth_m=1, solar_mj_m2=2, abs_along_ms=None))
    monkeypatch.setattr(factors, "heating", lambda *args: [dict(top_m_msl=1, sensible_mj_m2=2)]*14)
    monkeypatch.setattr(factors, "interpolate", lambda *args: {5000: dict(temperature=7)})
    monkeypatch.setattr(factors, "stability", lambda *args: {"lapse_850_700_c_km": 4})
    data = dict(surface=[], profile=[])
    point = dict(ridge_bearing_deg=90)
    extra = {h: {"levels": {"5000": dict(wind_u=u, wind_v=0)}} for h, u in [("9", 4), ("15", -3)]}
    values = factors.features(data, extra, point)
    assert values["speed15"] == 3
    assert values["wind_change"] == pytest.approx(7)
    assert values["speed_change"] == -1
    del extra["15"]
    assert factors.features(data, extra, point)["speed_change"] is None
