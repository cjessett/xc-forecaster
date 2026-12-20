import pytest

from xc.analysis.v1 import assert_available, local_day, rolling_splits, season


def test_all_sites_stay_together_across_pacific_seasons():
    june = local_day("2026-07-01T06:59:59Z")
    july = local_day("2026-07-01T07:00:00Z")
    assert (season(june), season(july)) == (2026, 2027)
    days = [july, june, "2024-10-01", july, june]
    folds = list(rolling_splits(days))
    assert folds == [(2026, [2], [1, 4]), (2027, [1, 2, 4], [0, 3])]
    assert list(rolling_splits(days, min_train_seasons=2)) == folds[1:]
    for _, train, test in folds:
        assert max(days[i] for i in train) < min(days[i] for i in test)


def test_dst_and_repeated_wall_hour():
    assert local_day("2026-03-08T07:59Z") == "2026-03-07"
    assert local_day("2026-03-09T07:00Z") == "2026-03-09"
    with pytest.raises(ValueError, match="unavailable"):
        assert_available([{"available_utc": "2026-11-01T01:00-08:00"}],
                         "2026-11-01T01:30-07:00")


def test_forecast_can_have_future_valid_time():
    assert_available([dict(run_utc="2026-12-05T12:00Z", available_utc="2026-12-05T16:00Z",
                           valid_utc="2026-12-06T18:00Z")], "2026-12-05T08:00-08:00")


@pytest.mark.parametrize("row", [
    {}, dict(available_utc="2026-12-05T10:00"),
    dict(available_utc="2026-12-05T17:00Z"),
    dict(available_utc="2026-12-05T15:00Z", run_utc="2026-12-05T18:00Z"),
    dict(available_utc="2026-12-05T15:00Z", valid_utc="2026-12-05T18:00Z"),
])
def test_unavailable_or_inconsistent_input_fails_closed(row):
    with pytest.raises(ValueError):
        assert_available([row], "2026-12-05T16:00Z")
