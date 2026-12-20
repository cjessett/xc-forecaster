from xc.forecast.gfs import ranges, select


def test_exact_cycle_and_availability():
    assert list(ranges("1:0:d:UGRD:850 mb:18\n2:20:d:VGRD:850 mb:18\n3:40:x")) == [
        ("u", 0, 19), ("v", 20, 39)]
    a, b, c = [f"2026-04-01T{t}:00Z" for t in ("00", "06", "18")]
    r = dict(source="GFS", issue_utc=a, available_utc=b, valid_utc=c)
    assert select([r], "GFS", a, c, b) == r
    assert select([r], "GFS", a, c, a) is None
    assert select([dict(r, issue_utc=b)], "GFS", a, c, b) is None
