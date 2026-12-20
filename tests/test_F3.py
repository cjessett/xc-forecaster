from xc.flights.ability import pilot_history
from xc.schemas.v1 import validate_row


def flight(day, pilot, km, route="triangle", site="EJ Bowl"):
    return dict(day=f"2026-01-{day:02d}", pilot_id=pilot, km=km, route=route, site=site)


def test_same_day_and_future_records_cannot_rewrite_ability():
    flights = [flight(day, pilot, km) for day in range(1, 5)
               for pilot, km in [("a", 65), ("b", 35)]]
    before = pilot_history(flights)
    after = pilot_history([flight(4, "b", 200), flight(5, "b", 250)] + flights[::-1])
    assert after[:-1] == before
    assert [r["ability_rank"] for r in before] == [50] * 6 + [100, 0]
    assert after[-1]["ability_rank"] == 100
    for row in after:
        validate_row("pilot_history", row)


def test_prior_days_are_unique_and_route_specific():
    flights = [flight(1, "a", 1), flight(1, "a", 90, site="VOR"),
               flight(1, "b", 60), flight(2, "a", 40),
               flight(2, "a", 25, "free"), flight(2, "c", 50, site="Nuthouse")]
    rows = pilot_history(flights, min_days=1)
    assert len(rows) == 4
    assert rows[-2]["prior_count"] == 0 and rows[-2]["ability_rank"] == 50
    assert rows[-1]["prior_count"] == 1 and rows[-1]["ability_rank"] == 100


def test_freeze_excludes_earlier_results_in_same_holdout():
    rows = [flight(1, "a", 80), flight(1, "b", 80), flight(2, "b", 150), flight(3, "a", 10)]
    last = pilot_history(rows, min_days=1, freeze_day="2026-01-02")[-1]
    assert last["prior_count"] == 1 and last["ability_rank"] == 50


def test_shrinkage_changes_sparse_ranking():
    flights = [flight(1, "a", 91), flight(9, "a", 80)]
    for d in range(1, 9):
        flights.extend([flight(d, "b", 90), flight(d, "c", 10)])
    assert pilot_history(flights, min_days=1, prior_days=0)[-1]["ability_rank"] == 100
    assert pilot_history(flights, min_days=1)[-1]["ability_rank"] == 50
