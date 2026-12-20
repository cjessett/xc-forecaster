from datetime import UTC, datetime, timedelta

import pytest

from xc.analysis.x1 import energy_mj, heating, stability, sunrise

T = datetime(2026, 12, 6, 14, tzinfo=UTC)
H = timedelta(hours=1)
POINT = dict(point_id="sb", latitude=34.494033, longitude=-119.70265)


def test_fractional_hour_and_gap():
    samples = {T: 0, T + H: 100, T + 2*H: 100}
    # 75 W/m² for 1800 s then 100 for 3600 s.
    assert energy_mj(samples, T + H/2, T + 2*H) == pytest.approx(0.495)
    assert energy_mj({T: -10, T + H: -10}, T, T + H) == pytest.approx(-0.036)
    del samples[T + H]
    assert energy_mj(samples, T, T + 2*H) is None


def test_independent_flux_coverage_and_top():
    rows = [dict(variable=k, point_id="sb", valid_utc=(T+i*H).isoformat(), value=v)
            for i in range(4) for k, v in dict(terrain=900, boundary_layer_depth=500,
            shortwave_radiation=100, sensible_heat_flux=None if i == 2 else 20).items()]
    assert T < sunrise(T.date(), POINT) < T + H
    series = heating(rows, POINT)
    assert series[4]["top_m_msl"] == 1400
    assert series[4]["solar_mj_m2"] > 0
    assert series[4]["sensible_mj_m2"] is None
    assert series[2]["sensible_mj_m2"] > 0
    assert series[5]["solar_mj_m2"] is None


def column(ground=500):
    return [dict(point_id="sb", valid_utc=T.isoformat(), level_value=p, model_terrain_m=ground,
                 variable=key, value=value)
            for p, z, temp in [(925, 800, 11), (900, 1000, 12), (875, 1200, 14),
                               (850, 1550, 5), (700, 3050, -4)]
            for key, value in [("temperature", temp), ("geopotential_height", z)]]


def test_lapse_and_inversion():
    assert stability(column()) == dict(lapse_925_850_c_km=8, lapse_850_700_c_km=6,
                                       inversion_c=3, valid_pairs=3)
    masked = stability(column(950))
    assert masked["lapse_925_850_c_km"] is None
    assert masked["inversion_c"] == 2
    assert stability(column(1600))["inversion_c"] is None
    assert stability([r for r in column() if r["level_value"] != 900])["inversion_c"] == 0


def test_ridge_layer_is_separate_from_pressure_levels():
    from xc.analysis.x1 import ridge_lapse

    profile = {4000: {"temperature": 10}, 5000: {"temperature": 6.952}}
    assert ridge_lapse(profile) == pytest.approx(10)
    assert ridge_lapse({}) is None
