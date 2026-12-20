from datetime import date
from urllib.error import HTTPError

from xc.pipeline import backfill as bf

DAY = date(2026, 12, 6)
POINTS = bf.load_points()[0]


def test_nine_points_read_one_tile(tmp_path, monkeypatch):
    downloads = []

    def download(url):
        downloads.append(url)
        return b"grid"

    def surface(day, point, fetch):
        assert fetch("metadata") == b"grid"
        assert fetch("3.1") == b"grid"
        return [dict(quality="ok", x=point["x"])], 8

    monkeypatch.setattr(bf, "_download", download)
    monkeypatch.setattr(bf, "surface_day", surface)
    args = tmp_path, [DAY], ["surface"], POINTS, [11]
    rows = bf.corridor(*args)
    assert len(rows) == 9
    for key, point in POINTS.items():
        data = bf.load(tmp_path / "surface" / key / f"{DAY}.json.gz")
        assert data["rows"][0]["x"] == point["x"]
    assert all(r["status"] == "cached" for r in bf.corridor(*args))
    assert downloads == ["metadata", "3.1"]


def test_missing_object_retries_only_on_next_pass(tmp_path, monkeypatch):
    calls = []

    def download(url):
        calls.append(url)
        if url == "tile" and calls.count(url) == 1:
            raise HTTPError(url, 404, "missing", None, None)
        return b"ok"

    def surface(day, point, fetch):
        fetch("metadata")
        try:
            fetch("tile")
        except HTTPError:
            return [dict(quality="missing", valid_utc="test", level_value=None,
                         variable="terrain")], 0
        return [dict(quality="ok")], 2

    monkeypatch.setattr(bf, "_download", download)
    monkeypatch.setattr(bf, "surface_day", surface)
    args = tmp_path, [DAY], ["surface"], POINTS, [11]
    assert all(r["status"] == "partial" for r in bf.corridor(*args))
    assert calls == ["metadata", "tile"]
    assert all(r["status"] == "saved" for r in bf.corridor(*args))
    assert calls == ["metadata", "tile", "tile"]


def test_estimate_scales_by_grid():
    single = bf.estimate([DAY], bf.COST, [11])
    route = bf.corridor_estimate([DAY], bf.COST, [11], POINTS)
    for name in bf.COST:
        count = 4 if name == "synoptic" else 1
        assert route[name]["cold_bytes"] == count * single[name]["cold_bytes"]
        assert route[name]["storage_bytes"] == 9 * single[name]["storage_bytes"]
