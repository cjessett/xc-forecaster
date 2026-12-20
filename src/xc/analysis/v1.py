"""Expanding season splits. Pass one Pacific day per row, including repeats."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")


def _instant(value):
    instant = datetime.fromisoformat(value) if isinstance(value, str) else value
    if not isinstance(instant, datetime) or instant.utcoffset() is None:
        raise ValueError("explicit offset required")
    return instant.astimezone(UTC)


def local_day(instant):
    return _instant(instant).astimezone(PACIFIC).date().isoformat()


def season(day):
    """Ending year, e.g. July 2025 through June 2026 is season 2026."""
    if isinstance(day, str):
        day = date.fromisoformat(day)
    if type(day) is not date:
        raise ValueError("use a Pacific date or call local_day first")
    return day.year + (day.month >= 7)


def rolling_splits(days, *, min_train_seasons=1):
    """Yield test season, training indices, test indices in original row order.

    Counts distinct observed seasons, including partial ones. Callers select
    complete seasons and reserve the final holdout before fitting transforms.
    """
    if type(min_train_seasons) is not int or min_train_seasons < 1:
        raise ValueError("positive number of training seasons required")
    labels = [season(day) for day in days]
    for year in sorted(set(labels))[min_train_seasons:]:
        train = [i for i, label in enumerate(labels) if label < year]
        test = [i for i, label in enumerate(labels) if label == year]
        yield year, train, test


def assert_available(records, issue_utc):
    """Check inputs for one replay, never the eventual evaluation targets.

    A forecast may be valid later. Observations and analyses have no run
    and must already be valid. Use available_utc for delayed label releases.
    """
    cutoff = _instant(issue_utc)
    for index, row in enumerate(records):
        run = row.get("run_utc")
        available = _instant(row.get("available_utc"))
        if available > cutoff:
            raise ValueError(f"row {index} unavailable at issue")
        if run is not None:
            if _instant(run) > available:
                raise ValueError(f"row {index} run after release")
        elif row.get("valid_utc") is not None and _instant(row["valid_utc"]) > cutoff:
            raise ValueError(f"row {index} future observation")
