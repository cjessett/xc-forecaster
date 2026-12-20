import json
from datetime import date
from urllib.error import HTTPError

import pytest

from xc.pipeline.archive import checkpoint, collect_day, load, load_points, report


def test_missing_archive_is_not_zero_weather():
    calls = []

    def missing(url):
        calls.append(url)
        raise HTTPError(url, 404, "missing", None, None)

    rows = collect_day(date(2016, 1, 1), load_points()[0], missing)
    assert len(calls) == len(set(calls)) == 104
    counts = report({"2016-01-01": rows})
    assert counts["complete_days"] == 0
    assert counts["fields"]["surface"]["missing"] == 56 * 9
    assert counts["fields"]["profile"]["missing"] == 48 * 9


def test_checkpoint_resume_and_stop(tmp_path):
    calls = []

    def collect(day, points, download):
        calls.append(day)
        return {"sb": {"surface": [{"quality": "ok"}], "profile": [{"quality": "below_terrain"}]}}

    for _ in range(2):
        checkpoint(2026, 12, tmp_path, download=lambda _: None, collect=collect)
    assert len(calls) == 19
    assert len(load(tmp_path / "2026/12.json.gz")) == 19
    summary = json.loads((tmp_path / "2026/12.summary.json").read_text())
    assert summary["complete_days"] == 19


def test_request_failure_never_committed(tmp_path):
    def fail(url):
        raise HTTPError(url, 503, "temporary", None, None)

    with pytest.raises(HTTPError):
        checkpoint(2024, 2, tmp_path, download=fail)
    assert not list(tmp_path.rglob("*.gz"))
