"""Verify archived corridor files and count daytime feature coverage offline."""

import argparse
import calendar
import json
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from xc.analysis.x3 import DIRECTIONS, daily
from xc.pipeline.archive import STOP, report
from xc.pipeline.backfill import days, load
from xc.weather.points import load_points
from xc.weather.profile import CODES, PRESSURES
from xc.weather.surface import FIELDS, PACIFIC

EXPECTED = {
    "surface": {(hour, name, None) for hour in range(5, 19) for name in FIELDS.values()},
    "profile": {(11, name, level) for level in PRESSURES for name in CODES.values()},
}


def check_fields(day, key, data):
    """Missing weather is allowed only as an explicit quality flag and null."""
    for source, expected in EXPECTED.items():
        actual = set()
        for row in data[source]:
            t = datetime.fromisoformat(row["valid_utc"])
            if t.utcoffset() is None or t.minute or t.second or t.microsecond:
                raise ValueError("invalid time")
            local = t.astimezone(PACIFIC)
            if local.date().isoformat() != day or row["point_id"] != key:
                raise ValueError("misplaced field")
            if (row["value"] is not None) != (row["quality"] == "ok"):
                raise ValueError("inconsistent missing value")
            actual.add((local.hour, row["variable"], row["level_value"]))
        if len(data[source]) != len(expected) or actual != expected:
            raise ValueError(f"unexpected fields for {day} {key} {source}")


def audit_month(path, year, month, points):
    path = Path(path)
    first = date(year, month, 1)
    last = min(STOP, date(year, month, calendar.monthrange(year, month)[1]))
    records = load(path)
    if set(records) != {str(day) for day in days(first, last)}:
        raise ValueError(f"date mismatch in {path}")
    summary = json.loads(path.with_suffix("").with_suffix(".summary.json").read_text())
    if summary != dict(report(records), bytes=path.stat().st_size):
        raise ValueError(f"summary mismatch in {path}")
    counts = Counter(days=len(records), complete=summary["complete_days"],
                     bytes=summary["bytes"], daytime_sb=0, daytime_all=0, wind_5000_all=0, no_profile=0, sb_shear_only_gap=0, sb_wind_5000_without_4000=0)
    for day, locations in records.items():
        if locations.keys() != points.keys():
            raise ValueError(f"point mismatch on {day}")
        valid = set()
        wind_points = 0
        any_profile = False
        for key, data in locations.items():
            check_fields(day, key, data)
            any_profile |= any(r["quality"] == "ok" for r in data["profile"])
            features = daily(data["surface"], data["profile"], points[key])
            wind_points += features["abs_along_ms"] is not None
            if key == "santa_barbara":
                missing = {k for k in DIRECTIONS if features[k] is None}
                counts["sb_shear_only_gap"] += missing == {"shear_ms_km"}
                if features["abs_along_ms"] is not None and features["shear_ms_km"] is None:
                    counts["sb_wind_5000_without_4000"] += 1
            if all(features[k] is not None for k in DIRECTIONS):
                valid.add(key)
        counts["daytime_sb"] += "santa_barbara" in valid
        counts["wind_5000_all"] += wind_points == len(points)
        counts["daytime_all"] += len(valid) == len(points)
        counts["no_profile"] += not any_profile
    return counts


def audit(root):
    points, _ = load_points()
    total = Counter()
    for year in range(2016, STOP.year + 1):
        annual = Counter()
        for month in range(1, 13):
            path = root / str(year) / f"{month:02}.json.gz"
            annual.update(audit_month(path, year, month, points))
        print(year, json.dumps(annual), flush=True)
        total.update(annual)
    return total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print("total", json.dumps(audit(parser.parse_args().root)))
