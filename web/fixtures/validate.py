"""Run with PYTHONPATH=src uv run --offline python web/fixtures/validate.py."""

import json
from datetime import datetime
from pathlib import Path

from xc.schemas.v1 import validate_row


def check(estimate, maximum=None):
    value = estimate["value"]
    assert estimate["sample_days"] >= 0
    if value is None:
        assert estimate["status"] == "unavailable" and estimate["reason"]
    else:
        assert estimate["status"] in ("experimental", "validated")
        if maximum is not None:
            assert 0 <= value <= maximum
    return value


def validate(data):
    validate_row("forecast", data)
    assert data["source"] == "mock"
    check(data["xc_percentile"], 100)
    check(data["atmosphere_percentile"], 100)
    assert check(data["preferred_route"]) in ("triangle", "free", "unclear", None)
    for kind in ("triangle", "free"):
        route = data["routes"][kind]
        check(route["route_percentile"], 100)
        distances = [check(route[k]) for k in ("p10_km", "median_km", "p90_km")]
        known = [x for x in distances if x is not None]
        assert known == sorted(known) and all(x >= 0 for x in known)
        low, high = check(route["p_gt100"], 1), check(route["p_gt130"], 1)
        if high is not None and low is not None:
            assert high <= low
    last, previous = None, 0
    for row in data["launch_bins"]:
        now = datetime.fromisoformat(row["time_utc"])
        assert last is None or now > last
        last = now
        assert row["n_launches"] >= row["n_days"] >= 0
        check(row["p_success"], 1)
        onset = check(row["p_onset_by"], 1)
        if onset is not None:
            assert onset >= previous
            previous = onset
    start, end, duration = [check(data["window"][k]) for k in
                            ("start_utc", "end_utc", "duration_min")]
    if start is None or end is None:
        assert duration is None
    else:
        delta = datetime.fromisoformat(end) - datetime.fromisoformat(start)
        assert delta.total_seconds() == 60 * duration >= 0
    for row in data["analogs"]["exceptional"]:
        assert row["best_triangle_km"] >= 100


if __name__ == "__main__":
    for name in ("valid", "sparse", "unavailable"):
        validate(json.loads(Path(__file__).with_name(name + ".json").read_text()))
        print(name, "OK")
