"""Weather-only analogs for one Pacific day at Santa Barbara."""

import argparse
import json
import secrets
from datetime import date
from math import hypot, isfinite
from pathlib import Path
from statistics import pstdev

from xc.analysis.factors import REVISION
from xc.analysis.v1 import season
from xc.analysis.x3 import daily
from xc.flights.days import REGION, summarize_days
from xc.flights.parse import parse_snapshots
from xc.pipeline.backfill import load
from xc.weather.points import load_points

FIELDS = {"depth_m": ("Boundary layer", "m"), "solar_mj_m2": ("Solar energy", "MJ/m²"),
          "shear_ms_km": ("Ridge shear", "m/s/km"), "abs_along_ms": ("Along-ridge speed", "m/s")}
PUBLIC = ("n_pilots", "best_triangle_km", "best_free_km", "first_20km_utc")


def archive(weather, flights, target):
    point = load_points()[0]["santa_barbara"]
    rows = []
    for path in sorted(weather.glob("*/*.json.gz")):
        for day, sites in load(path).items():
            if day > target:
                continue
            site = sites["santa_barbara"]
            row = daily(site["surface"], site["profile"], point)
            if row["day"] != day:
                raise ValueError("wrong weather date")
            rows.append(row)
    snapshots = [json.loads((flights / f"history-{y}.json").read_text()) for y in range(2016, 2027)]
    parsed = parse_snapshots(snapshots, key=secrets.token_bytes(32), source_revision=REVISION)
    outcomes = {r["day"]: r for r in summarize_days(parsed.flights, parsed.coverage)
                if r["site"] == REGION}
    return rows, outcomes


def nearest(target, rows, outcomes, limit=5):
    """Use earlier seasons for scaling and all strictly earlier days for retrieval."""
    if limit < 1:
        raise ValueError("positive limit required")
    weather = {}
    for row in rows:
        day = date.fromisoformat(row["day"]).isoformat()
        if day > target:
            continue
        if day in weather:
            raise ValueError("duplicate weather day")
        weather[day] = row
    complete = {d: r for d, r in weather.items()
                if all(r.get(k) is not None and isfinite(r[k]) for k in FIELDS)}
    query = complete.pop(target, None)
    train = [r for d, r in complete.items() if season(d) < season(target)]
    coverage = dict(prior_days=len(weather) - int(target in weather), complete_days=len(complete),
                    scaling_days=len(train))
    result = dict(analogs=dict(all=[], exceptional=[]), coverage=coverage)
    if query is None or len(train) < 30:
        return dict(result, reason="missing_target_weather" if query is None else "sparse_history")
    scales = {k: pstdev(r[k] for r in train) for k in FIELDS}
    if not all(scales.values()):
        return dict(result, reason="constant_feature")

    ranked = []
    for day, row in complete.items():
        delta = {k: row[k] - query[k] for k in FIELDS}
        z = {k: delta[k] / scales[k] for k in FIELDS}
        differences = [f"{label} {delta[k]:+.2f} {unit}"
                       for k in sorted(z, key=lambda k: -abs(z[k]))[:2]
                       for label, unit in [FIELDS[k]] if z[k]]
        ranked.append((hypot(*z.values()), day, differences))

    exceptional = recorded = 0
    for score, day, differences in sorted(ranked):
        outcome = outcomes.get(day, {})
        entry = dict(day=day, distance_score=score, main_differences=differences,
                     **{k: outcome.get(k) for k in PUBLIC})
        entry["coverage"] = outcome.get("coverage", "unknown")
        if len(result["analogs"]["all"]) < limit:
            result["analogs"]["all"].append(entry)
        km = entry["best_triangle_km"]
        if km is not None:
            recorded += 1
            if km >= 100:
                exceptional += 1
                if exceptional <= limit:
                    result["analogs"]["exceptional"].append(entry)
    coverage.update(triangle_days=recorded, exceptional_days=exceptional)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weather", type=Path)
    parser.add_argument("flights", type=Path)
    parser.add_argument("target", type=lambda s: date.fromisoformat(s).isoformat())
    args = parser.parse_args()
    print(json.dumps(nearest(args.target, *archive(args.weather, args.flights, args.target)), indent=2))
