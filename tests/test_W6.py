from datetime import date

import pytest

from xc.pipeline import backfill as bf

DATES = bf.days(date(2026, 12, 5), date(2026, 12, 7))
POINT = {"point_id": "santa_barbara"}


def test_interrupted_three_day_run(tmp_path):
    calls = []

    def fetch(root, source, day, point, hours, surface):
        calls.append(day)
        if len(calls) == 2:
            raise KeyboardInterrupt()
        return [{"day": str(day)}], []

    args = tmp_path, DATES, ["surface"], POINT, [11]
    with pytest.raises(KeyboardInterrupt):
        bf.run(*args, reader=fetch)
    resumed = bf.run(*args, reader=fetch)
    assert [r["status"] for r in resumed] == ["cached", "saved", "saved"]
    assert calls == [DATES[0], DATES[1], DATES[1], DATES[2]]
    assert all(r["status"] == "cached" for r in bf.run(*args, reader=fetch))
    assert len(calls) == 4


def test_failed_and_partial_days_are_retried(tmp_path):
    def broken(root, source, day, *args):
        if day == DATES[0]:
            raise TimeoutError("server")
        return [], [{"quality": "missing"}] if day == DATES[1] else []

    args = tmp_path, DATES, ["surface"], POINT, [11]
    assert [r["status"] for r in bf.run(*args, reader=broken)] == ["failed", "partial", "saved"]
    assert [r["status"] for r in bf.run(*args, reader=lambda *a: ([], []))] == [
        "saved", "saved", "cached"]
    assert len((tmp_path / "runs.jsonl").read_text().splitlines()) == 6


def test_reuse_pending_reads(tmp_path, monkeypatch):
    downloads = []

    def surface(day, point, fetch):
        assert fetch("example") == b"payload"
        if not downloads:
            downloads.append(1)
            raise TimeoutError()
        return [], 0

    monkeypatch.setattr(bf, "surface_day", surface)
    monkeypatch.setattr(bf, "_download", lambda url: b"payload")
    args = tmp_path, DATES[:1], ["surface"], POINT, [11]
    assert bf.run(*args)[0]["status"] == "failed"
    monkeypatch.setattr(bf, "_download", lambda url: pytest.fail("download repeated"))
    assert bf.run(*args)[0]["status"] == "saved"


def test_dry_run_deduplicates_prior_hours_and_normal_years():
    estimate = bf.estimate(DATES, bf.COST, [11])
    assert estimate["synoptic"]["cold_bytes"] == (90 + 4) * 295_000
    assert estimate["profile"]["cold_bytes"] == 3 * 1_400_000
    with pytest.raises(ValueError):
        bf.days(DATES[-1], DATES[0])


def test_profile_hours_are_part_of_cache_identity(tmp_path):
    args = tmp_path, DATES[:1], ["surface", "profile"], POINT
    for hours in ([10], [10, 11]):
        records = bf.run(*args, hours, reader=lambda *args: ([], []))
        assert records[-1]["status"] == "saved"


def test_default_is_offline(tmp_path, monkeypatch, capsys):
    import json
    import sys
    monkeypatch.setattr(sys, "argv", ["backfill", "2026-12-05", "2026-12-07",
                                     "--providers", "profile", "--profile-hours", "11",
                                     "--root", str(tmp_path / "test")])
    monkeypatch.setattr(bf, "run", lambda *args, **kwargs: pytest.fail("network activated"))
    bf.main()
    estimate = json.loads(capsys.readouterr().out)
    assert set(estimate) == {"surface", "profile"}
    assert estimate["profile"]["cold_bytes"] == 4_200_000
    assert not (tmp_path / "test").exists()
