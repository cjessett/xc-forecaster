import math
import struct
from datetime import UTC, datetime, timedelta

import pytest

from xc.weather.synoptic import HEADER, SIZE, grid, height_row, normal_hours, synoptic

POINT = {"point_id": "sb", "latitude": 34.494033, "longitude": -119.70265}
T = datetime(2026, 12, 6, 18, tzinfo=UTC)


def test_nearest_cell_range_and_unit_conversion():
    width = 524288
    count = math.ceil(SIZE / width)
    directory = list(range(2048, 2048 + count * 100, 100))
    header = (bytes([2, 1, 33, 4]) + struct.pack("<III", SIZE, width, directory[-1] + 100)
              + struct.pack(f"<{count}I", *directory)).ljust(HEADER, b"\0")
    assert grid(POINT) == (222, 961)
    offset = ((21 * 721 + 222) * 1440 + 961) * 4

    def fetch(index, start, stop):
        assert index == 1112658
        if start == 0:
            return header
        assert start == directory[offset // width] and stop == start + 100
        return b"x" * 100

    def decode(frame):
        assert struct.unpack_from("<IIII", frame, 4) == (width, width, 120, 20)
        raw = bytearray(width)
        struct.pack_into("<f", raw, offset % width, 5600 * 9.80665)
        return raw

    row = height_row(T, POINT, fetch=fetch, decode=decode)
    assert row["value"] == pytest.approx(5600, abs=0.001)
    assert row["unit"] == "m" and row["level_value"] == 500
    assert row["available_utc"] is None


def test_calendar_alignment_and_february_29():
    march = normal_hours(datetime(2024, 3, 1, 6, tzinfo=UTC))
    assert len(march) == 30
    assert all(h.strftime("%m-%d %H") == "03-01 06" for h, in march)
    leap = normal_hours(datetime(2024, 2, 29, 6, tzinfo=UTC))
    assert all((a.month, a.day, b.month, b.day) == (2, 28, 3, 1) for a, b in leap)
    assert [a.year for a, _ in leap] == list(range(1986, 2016))


def test_anomaly_and_change_use_different_references():
    t = datetime.fromisoformat("2026-12-05T16:00:00-08:00")

    def reader(hour, point):
        value = {t: 5600, t - timedelta(hours=24): 5650}.get(hour, 5700)
        return dict(point_id=point["point_id"], valid_utc=hour.isoformat(),
                    unit="m", level_value=500, variable="geopotential_height", value=value)

    features, rows = synoptic(t, POINT, reader=reader)
    assert len(rows) == 32
    assert features["day"] == "2026-12-05"
    assert features["anomaly_m"] == -100
    assert features["change_24h_m"] == -50
    assert features["normal_years"] == 30
    assert all("T00:00" in r["valid_utc"] for r in rows)


@pytest.mark.parametrize("when", [T.replace(year=2015), T.replace(tzinfo=None), T.replace(minute=30)])
def test_invalid_targets(when):
    with pytest.raises(ValueError):
        normal_hours(when)


def test_bad_frame_and_missing_normal_fail_closed():
    with pytest.raises(ValueError, match="encoding"):
        height_row(T, POINT, fetch=lambda *args: b"bad")

    def incomplete(hour, point):
        return dict(point_id="sb", valid_utc=hour.isoformat(), level_value=500,
                    unit="m", variable="geopotential_height",
                    value=math.nan if hour.year == 1999 else 5600)

    with pytest.raises(ValueError, match="inconsistent"):
        synoptic(T, POINT, reader=incomplete)
