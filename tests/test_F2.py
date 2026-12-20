"""Synthetic daily outcomes through the F1 -> F2 interface."""

import pytest

from xc.flights.days import REGION, SITES, summarize_days
from xc.flights.parse import parse_snapshots
from xc.schemas.v1 import validate_row

DAY = "2026-12-06"


def flight(number, km, *, pilot="A", site="EJ Bowl", route="FREE_FLIGHT"):
    return dict(launch=site, pilot=pilot, at=f"{DAY}T18:{number:02}:00Z",
                routeType=route, km=km, link=f"https://example.org/flights/{number}")


def archive(*rows):
    return parse_snapshots([{DAY: {"checked": 123, "flights": list(rows)}}],
                           source_revision="fixture", key=b"synthetic")


def test_distinct_pilots_and_earliest_productive_launch_across_sites():
    data = archive(flight(1, 8), flight(2, 20, site="VOR"),
                   flight(3, 71, pilot="B", route="FAI_TRIANGLE"),
                   flight(4, 52, route="FREE_TRIANGLE"),
                   flight(0, 190, pilot="C", site="Nuthouse"))
    rows = summarize_days(data.flights[::-1] + data.flights, data.coverage)
    assert [r["site"] for r in rows] == [*SITES, REGION]
    for row in rows:
        validate_row("days", row)
    ej, skyport, vor, region = rows
    assert region == dict(day=DAY, site=REGION, coverage="reported", n_flights=4,
                          n_pilots=2, first_launch_utc=f"{DAY}T18:01:00Z",
                          first_20km_utc=f"{DAY}T18:02:00Z",
                          best_free_km=20, best_triangle_km=71)
    assert (ej["n_flights"], ej["n_pilots"]) == (3, 2)
    assert ej["first_20km_utc"] == f"{DAY}T18:03:00Z"
    assert skyport["n_flights"] == 0
    assert vor["best_triangle_km"] is None


def test_free_only_short_day():
    data = archive(flight(1, 19.99), flight(2, 0))
    region = summarize_days(data.flights, data.coverage)[-1]
    assert (region["n_flights"], region["n_pilots"]) == (2, 1)
    assert region["first_20km_utc"] is None
    assert region["best_triangle_km"] is None
    assert region["best_free_km"] == 19.99


def test_empty_quarantined_and_missing_dates():
    empty = archive()
    rejected = archive(flight(0, 50, route="OTHER"))
    for data, status in [(empty, "checked_empty"), (rejected, "reported")]:
        rows = summarize_days(data.flights, data.coverage)
        assert len(rows) == 4
        for row in rows:
            assert row["coverage"] == status
            assert row["n_flights"] == row["n_pilots"] == 0
            assert row["first_launch_utc"] is row["first_20km_utc"] is None
            assert row["best_triangle_km"] is row["best_free_km"] is None
    assert summarize_days([], []) == []


def test_local_date_survives_bucket_mismatch_and_fractional_times():
    early = dict(flight(1, 25), at=f"{DAY}T07:59:00Z")
    later = dict(flight(2, 26), at=f"{DAY}T07:59:00.100Z")
    data = archive(early, later)
    regions = [row for row in summarize_days(data.flights, data.coverage)
               if row["site"] == REGION]
    assert [row["day"] for row in regions] == ["2026-12-05", DAY]
    assert regions[0]["first_20km_utc"] == early["at"]
    assert regions[0]["coverage"] == "unknown"
    assert regions[1]["n_flights"] == 0


def test_conflicts_must_be_reconciled_upstream():
    data = archive(flight(1, 10))
    with pytest.raises(ValueError, match="conflicting flight_id"):
        summarize_days([*data.flights, dict(data.flights[0], km=11)], data.coverage)
