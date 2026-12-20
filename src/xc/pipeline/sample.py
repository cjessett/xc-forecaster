"""Two-day historical join. Read local snapshots and emit regional aggregates only."""

import argparse
import json
import secrets
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from xc.analysis.v1 import local_day
from xc.flights.days import REGION, SITES, summarize_days
from xc.flights.parse import parse_snapshots
from xc.weather.surface import FIELDS, PACIFIC, mixing_top

REVISION = "0c8c773b783cdd446e41c572e6c376b07cbb59ac"
DAYS = ("2026-12-05", "2026-12-06")


def join_days(parsed, weather):
    """Weather drives the calendar. Each flight contributes once per regional day."""
    daily = {r["day"]: r for r in summarize_days(parsed.flights, parsed.coverage)
             if r["site"] == REGION}
    hours = defaultdict(dict)
    for row in weather:
        if row["point_id"] != "santa_barbara" or row["source"] != "hrrr_sfc_anl":
            raise ValueError("expected Santa Barbara surface analyses")
        utc = row["valid_utc"]
        hour = datetime.fromisoformat(utc).astimezone(PACIFIC)
        key = (local_day(utc), hour.hour)
        if hour.minute or hour.second or hour.microsecond:
            raise ValueError("expected hourly analysis")
        variable = row["variable"]
        if variable in hours[key]:
            raise ValueError("duplicate weather field")
        hours[key][variable] = row["value"]
    output = []
    for day in sorted({day for day, _ in hours}):
        summary = daily.get(day)
        originals = {f["flight_id"]: f for f in parsed.flights
                     if f["day"] == day and f["site"] in SITES}
        maximum = max((f["km"] for f in originals.values() if f["route"] == "triangle"),
                      default=None)
        if len(originals) != (summary["n_flights"] if summary else 0):
            raise ValueError("flight count changed during join")
        if summary and maximum != summary["best_triangle_km"]:
            raise ValueError("triangle maximum changed during join")
        samples = []
        for h in range(5, 19):
            values = hours.get((day, h), {})
            if set(values) != set(FIELDS.values()):
                raise ValueError(f"incomplete weather rows for {day} hour {h}")
            top = mixing_top(values["terrain"], values["boundary_layer_depth"])
            samples.append(dict(hour=h, top_m_msl=top, **values))
        output.append(dict(day=day, before=len(originals), regional=summary, hours=samples))
    return output


def sample(folder, weather, key):
    def select(rows):
        return {day: rows[day] for day in DAYS if day in rows}

    history = json.loads((folder / "history-2026.json").read_text())
    recent = json.loads((folder / "flights.json").read_text())
    parsed = parse_snapshots([select(history)], {"days": select(recent["days"])},
                             key=key, source_revision=REVISION)
    joined = join_days(parsed, weather)
    if tuple(r["day"] for r in joined) != DAYS:
        raise ValueError("expected both sample days")
    return dict(revision=REVISION, issues=len(parsed.issues), days=joined)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Ridgecast snapshots at REVISION")
    parser.add_argument("weather", type=Path, nargs="+", help="W3 JSONL files")
    args = parser.parse_args()
    weather = (json.loads(line) for path in args.weather for line in path.read_text().splitlines())
    # This aggregate-only run needs no persistent pilot IDs.
    print(json.dumps(sample(args.folder, weather, secrets.token_bytes(32)), allow_nan=False))
