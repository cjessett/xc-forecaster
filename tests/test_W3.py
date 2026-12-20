import json
import struct
from datetime import date
from urllib.error import HTTPError

import pytest

from xc.weather.surface import mixing_top, surface_day

POINT = dict(point_id="test", x=226, y=462)
DAY = date(2026, 12, 6)


def fetch(url):
    code = url.split("/")[-2]
    if url.endswith(".zarray"):
        return json.dumps(dict(zarr_format=2, chunks=[150, 150], shape=[1059, 1799],
                               filters=None, compressor={"id": "blosc"}, order="C",
                               dtype="<f2", fill_value=-9999)).encode()
    assert url.endswith("/3.1")
    # Fake decoder input, with a nonzero cell only at the expected y,x.
    raw = bytearray(45000)
    value = dict(HGT=950, HPBL=630, DSWRF=410, SHTFL=-10)[code]
    struct.pack_into("<e", raw, (12 * 150 + 76) * 2, value)
    return bytes(raw)


def run(reader=fetch, day=DAY):
    return surface_day(day, POINT, fetch=reader, unpack=lambda tile, size: tile)


def test_clock_cell_units_and_flux_sign():
    rows, size = run()
    assert len(rows) == 56
    assert size == 56 * (45000 + len(fetch("test/.zarray")))
    assert rows[0]["valid_utc"] == "2026-12-06T13:00:00+00:00"
    assert rows[-1]["valid_utc"] == "2026-12-07T02:00:00+00:00"
    assert run(day=date(2026, 7, 1))[0][0]["valid_utc"].endswith("T12:00:00+00:00")
    assert all(r["run_utc"] is None and r["available_utc"] is None for r in rows)
    assert all(r["model_terrain_m"] == 950 and r["quality"] == "ok" for r in rows)
    assert mixing_top(rows[1]["model_terrain_m"], rows[1]["value"]) == 1580
    assert [(r["value"], r["unit"]) for r in rows[2:4]] == [(410, "W/m2"), (-10, "W/m2")]


def test_missing_tile_and_half_precision_fill():
    def gaps(url):
        if url.endswith("HGT/3.1"):
            raise HTTPError(url, 404, "missing", None, None)
        if url.endswith("HPBL/3.1"):
            return struct.pack("<e", -9999) * 22500
        return fetch(url)

    rows, _ = run(gaps)
    assert [r["quality"] for r in rows[:3]] == ["missing", "fill", "ok"]
    assert rows[0]["value"] is rows[1]["value"] is None
    assert all(r["model_terrain_m"] is None for r in rows)
    assert mixing_top(None, 500) is mixing_top(950, None) is mixing_top(950, -1) is None


def test_server_error_is_not_a_gap():
    def failed(url):
        raise HTTPError(url, 503, "retry", None, None)

    with pytest.raises(HTTPError):
        run(failed)


def test_truncated_tile_rejected():
    with pytest.raises(ValueError, match="decoded tile size"):
        run(lambda url: fetch(url) if url.endswith(".zarray") else b"bad")


def test_transient_retry_budget(monkeypatch):
    from xc.weather import surface

    calls = []

    def busy(url):
        calls.append(url)
        raise HTTPError(url, 503, "busy", None, None)

    monkeypatch.setattr(surface, "read", busy)
    monkeypatch.setattr(surface, "sleep", lambda seconds: None)
    with pytest.raises(HTTPError):
        surface._download("https://example.org")
    assert len(calls) == 3
