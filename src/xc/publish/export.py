"""Build public retrospective snapshots from local archives. No network calls."""
import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import secrets

from xc.analysis.d1 import examples, fit
from xc.analysis.d3 import compare, ROUTES
from xc.analysis.n1 import archive, nearest, REVISION, parse_snapshots, PUBLIC
from xc.analysis.v1 import season
from xc.analysis.x3 import analyze, _complete
from xc.schemas.v1 import validate_row


def metric(value=None, days=0, reason="Insufficient prior seasons"):
    if value is None:
        return dict(status="unavailable", value=None, sample_days=days, reason=reason)
    return dict(status="experimental", value=value, sample_days=days)


def export(rank, analogs, estimates, comparison, built, first, observed):
    day = rank["day"]
    public = {kind: [{k: row[k] for k in ("day", "distance_score", "main_differences", *PUBLIC)}
                     for row in analogs[kind]] for kind in ("all", "exceptional")}
    routes = {}
    for route in ROUTES:
        values, days = estimates[route]
        out = {k: metric(v, days) for k, v in zip(("p10_km","median_km","p90_km"), values)}
        if values[0] is not None and not 0 <= values[0] <= values[1] <= values[2]:
            raise ValueError("invalid quantiles")
        out["route_percentile"] = metric(comparison["ranks"][route], comparison["days"][route])
        for t in (100, 130):
            out[f"p_gt{t}"] = metric(reason="Unvalidated tail probability")
        routes[route] = out
    def distance(route):
        v = observed.get(f"best_{route}_km")
        return f"{v:.1f} km" if v is not None else "unrecorded"
    window = {k: metric(reason="Hourly ridge profiles unavailable") for k in
              ("start_utc","end_utc","duration_min")}
    window["method"] = "mixing-v1"
    result = dict(schema_version="v1", day=day, site="Santa Barbara", source="HRRR · Ridgecast",
                  model_version="retrospective-v1", issue_utc=built, horizon_hours=0,
                  reference_period=f"{first} through June {season(day)-1}", coverage="partial",
                  warnings=[f"Recorded on this day · Triangle {distance('triangle')} · Free {distance('free')}",
                            "Experimental estimates use historical weather. Dashes indicate insufficient evidence."],
                  atmosphere_percentile=metric(rank["atmosphere_percentile"], rank["reference_days"]),
                  xc_percentile=routes["triangle"]["route_percentile"], routes=routes,
                  preferred_route=metric(comparison["preferred_route"], comparison["paired_days"]),
                  launch_bins=[], window=window, analogs=public)
    validate_row("forecast", result)
    return json.dumps(result, allow_nan=False, separators=(",", ":"))


def build(weather, outcomes, flights, dest):
    dest.mkdir(exist_ok=True, parents=True)
    built = datetime.now(UTC).isoformat()
    ranks = {r["day"]: r for r in analyze(weather)["ranks"]}
    complete = sorted((r for r in weather if _complete(r)), key=lambda r: r["day"])
    train, history, dates = [], [], []
    for year in sorted({season(r["day"]) for r in complete}):
        batch = [r for r in complete if season(r["day"]) == year]
        models = {}
        for route in ROUTES:
            rows = examples(train, flights, route, f"{year-1}-07-01")
            models[route] = fit(rows), len({r["day"] for r in rows})
        seasonal = []
        for r in batch:
            day = r["day"]
            if ranks[day]["atmosphere_percentile"] is None:
                continue
            estimates = {k: (model(r) if model else [None]*3, n) for k,(model,n) in models.items()}
            target = dict(day=day, horizon_hours=0, trained_through=year-1,
                          **{k: v[0][1] for k,v in estimates.items()})
            comparison = compare(target, history, draws=199)
            seasonal.append(target)
            matches = nearest(day, complete, outcomes)["analogs"]
            body = export(ranks[day], matches, estimates, comparison, built, complete[0]["day"],
                          outcomes.get(day, {}))
            (dest/f"{day}.json").write_text(body)
            dates.append(day)
        train.extend(batch)
        history.extend(seasonal)
    if not dates:
        raise ValueError("empty archive")
    (dest/"dates.json").write_text(json.dumps(dates[::-1]))
    print(len(dates), dates[0], dates[-1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("weather", "flights", "dest"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    weather, outcomes = archive(args.weather, args.flights, "2026-12-12")
    snapshots = [json.loads((args.flights/f"history-{y}.json").read_text()) for y in range(2016, 2027)]
    parsed = parse_snapshots(snapshots, key=secrets.token_bytes(32), source_revision=REVISION)
    build(weather, outcomes, parsed.flights, args.dest)
