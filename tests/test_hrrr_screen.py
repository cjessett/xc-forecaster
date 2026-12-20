from datetime import datetime
import pytest
from xc.forecast.hrrr import fetch, ranges, CODES, LEVELS


def test_bounded_profile():
    parts = [f"{code}:{p} mb" for p in LEVELS for code in CODES] + ["HGT:surface", "TMP:surface"]
    index = "\n".join(f"{i}:{i*50}:d:{s}:13 hour fcst:" for i,s in enumerate(parts))
    assert ranges(index)[0,"HGT"] == (1000,1049)
    with pytest.raises(ValueError, match="incomplete"):
        ranges(index.split("\n", 1)[1])


def test_decision_cutoff():
    def late(*args):
        return b"", datetime.fromisoformat("2026-12-20T11:00Z")
    with pytest.raises(ValueError, match="unavailable"):
        fetch("2026-12-20T06:00Z", 13, "2026-12-20T10:00Z", late)
    with pytest.raises(ValueError, match="Pacific"):
        fetch("2026-12-20T06:00Z", 12, "2026-12-20T10:00Z", late)
