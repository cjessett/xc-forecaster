"""Matched 5,000 ft corridor wind comparisons. All wind outputs in mph."""

import argparse
import json
import secrets
from datetime import datetime
from math import hypot
from pathlib import Path
from statistics import fmean

from xc.analysis.factors import REVISION, evaluate, matched
from xc.analysis.v1 import PACIFIC
from xc.analysis.x2 import project
from xc.flights.days import REGION, summarize_days
from xc.flights.parse import parse_snapshots
from xc.pipeline.backfill import load
from xc.weather.points import load_points
from xc.weather.profile import interpolate

SECTIONS = {
    "coast": ("montecito", "carpinteria", "rincon"),
    "central": ("casitas", "ojai", "upper_ojai"),
    "east": ("santa_paula", "fillmore"),
}
HOURS = (9, 11, 15)
BASE = "sb15"


def metrics(points, winds):
    """Require every point at all three hours for like-for-like comparisons."""
    result = {}
    by_hour = {}
    for hour in HOURS:
        axis, speeds, crosses = {}, {}, {}
        for key, point in points.items():
            row = winds.get(hour, {}).get(key, {})
            u, v = row.get("wind_u"), row.get("wind_v")
            if u is None or v is None:
                return None
            u, v = u / 0.44704, v / 0.44704
            axis[key], crosses[key] = project(u, v, point["ridge_bearing_deg"])
            speeds[key] = hypot(u, v)
        by_hour[hour] = fmean(axis.values())
        if hour == 15:
            result[BASE] = speeds["santa_barbara"]
        for name, keys in SECTIONS.items():
            result[f"{name}{hour}"] = fmean(speeds[k] for k in keys)
        if hour in (11, 15):
            result[f"cross{hour}"] = max(map(abs, crosses.values()))
            result[f"along{hour}"] = by_hour[hour]
            if hour == 11:
                result["outbound"] = max(0, -min(axis.values()))
            else:
                result["return"] = max(0, max(axis.values()))
    # Positive means more eastward support early than late. This can also
    # happen when only one leg is favorable, so report both headwinds.
    result["shift"] = by_hour[11] - by_hour[15]
    result["worst_leg"] = max(result["outbound"], result["return"])
    return result


def extract(day, locations, supplemental, points):
    winds = {h: {} for h in HOURS}
    for key in points:
        for hour in HOURS:
            if hour == 11:
                rows = locations[key]["profile"]
                times = {r["valid_utc"] for r in rows}
                stamp, = times
                row = interpolate(rows)[5000]
            else:
                entry = supplemental[key][str(hour)]
                stamp, row = entry["valid_utc"], entry["levels"]["5000"]
            instant = datetime.fromisoformat(stamp)
            if instant.utcoffset() is None:
                raise ValueError("missing time zone")
            local = instant.astimezone(PACIFIC)
            if str(local.date()) != day or local.hour != hour:
                raise ValueError("misaligned corridor reading")
            winds[hour][key] = row
    return metrics(points, winds)


def dataset(weather, flights, extra):
    inputs = [json.loads((flights / f"history-{y}.json").read_text()) for y in range(2016, 2027)]
    parsed = parse_snapshots(inputs, key=secrets.token_bytes(32), source_revision=REVISION)
    best = {r["day"]: r["best_triangle_km"] for r in summarize_days(parsed.flights, parsed.coverage)
            if r["site"] == REGION and r["best_triangle_km"] is not None}
    points = load_points()[0]
    rows = []
    for year in range(2018, 2027):
        supp = load(extra / f"{year}.json.gz")
        for m in range(1, 13):
            dates = sorted(d for d in supp if d.startswith(f"{year}-{m:02}-") and d in best)
            if not dates:
                continue
            month = load(weather / str(year) / f"{m:02}.json.gz")
            for day in dates:
                values = extract(day, month[day], supp[day], points)
                if values is not None:
                    rows.append(dict(day=day, km=best[day], **values))
    return rows


def compare(rows, threshold=100, draws=4999):
    if not rows or len({r["day"] for r in rows}) != len(rows):
        raise ValueError("expected unique covered days")
    records = [dict(r, event=int(r["km"] >= threshold)) for r in rows]
    names = [k for k in rows[0] if k not in ("day", "km", BASE)]
    contrasts = {name: matched(records, name, draws) for name in [BASE, *names]}
    previous = 0
    ordered = sorted((contrasts[n]["p"], n) for n in names if contrasts[n])
    for i, (p, name) in enumerate(ordered):
        previous = min(1, max(previous, p * (len(names) - i)))
        contrasts[name]["holm"] = previous
    models = {"calendar": ([], False), BASE: ([BASE], False)}
    models.update({name: ([BASE, name], False) for name in names})
    models["both_legs"] = ([BASE, "outbound", "return"], False)
    return dict(days=len(rows), events=sum(r["event"] for r in records), contrasts=contrasts,
                evaluation=evaluate(records, models))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("weather", "flights", "extra"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    rows = dataset(args.weather, args.flights, args.extra)
    print(json.dumps(dict(primary=compare(rows),
                          without_record=compare([r for r in rows if r["day"] != "2026-12-06"]),
                          high_distance=compare(rows, 120),
                          record=next(r for r in rows if r["day"] == "2026-12-06")), indent=2))
