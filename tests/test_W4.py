import json
import struct
from datetime import UTC, datetime
from math import hypot

import pytest

from xc.weather.profile import ALTITUDES_FT, earth_wind, interpolate, pressure_rows


def column():
    return [dict(point_id="sb", valid_utc="2026-12-06T19:00Z", level_kind="pressure",
                 model_terrain_m=953, level_value=p, variable=name, value=value)
            for p, z in [(925, 800), (900, 1100), (875, 1300), (850, 1600)]
            for name, value in dict(geopotential_height=z, wind_u=z / 100,
                                    wind_v=-z / 100, temperature=20 - z / 100).items()]


def test_linear_interpolation_and_bounds():
    targets = interpolate(column())
    assert tuple(targets) == ALTITUDES_FT
    assert targets[3000]["quality"] == "below_terrain"
    assert targets[4000]["wind_u"] == pytest.approx(12.192)
    assert targets[5000]["wind_v"] == pytest.approx(-15.24)
    assert targets[5000]["temperature"] == pytest.approx(4.76)
    assert targets[6500]["quality"] == "unbracketed"
    assert targets[10000]["wind_u"] is None


def test_gap_and_mixed_columns():
    rows = [r for r in column() if r["level_value"] != 875]
    assert interpolate(rows)[4000]["wind_u"] is None
    rows[0]["point_id"] = "other"
    with pytest.raises(ValueError):
        interpolate(rows)


def test_rotation_and_missing_component():
    u, v = earth_wind(3, 4, -119.7)
    assert hypot(u, v) == pytest.approx(5)
    assert u < 3 and v > 4
    assert earth_wind(None, 4, -119.7) == (None, None)


def test_pressure_reader_mask_and_kelvin_conversion():
    def fetch(url):
        if url.endswith(".zarray"):
            return json.dumps(dict(zarr_format=2, chunks=[150, 150], shape=[1059, 1799],
                                   filters=None, compressor={"id": "blosc"}, order="C",
                                   dtype="<f4", fill_value=-9999)).encode()
        assert "/prs/20261206/20261206_19z_anl.zarr/" in url
        height = 900 if "950mb" in url else 1700
        value = dict(HGT=height, TMP=280, UGRD=3, VGRD=4)[url.split("/")[-2]]
        return struct.pack("<f", value) * 22500

    rows, size = pressure_rows(datetime(2026, 12, 6, 19, tzinfo=UTC),
                               dict(point_id="sb", longitude=-119.7, x=226, y=462),
                               953, fetch=fetch, unpack=lambda b, n: b)
    assert len(rows) == 48 and size > 0
    assert rows[1]["value"] is None and rows[1]["quality"] == "below_terrain"
    assert rows[5]["value"] == pytest.approx(6.85)
