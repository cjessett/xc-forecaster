"""Rank days by evidence for a recorded triangle strictly over 100 km."""
import json
from math import hypot
from pathlib import Path
from xc.analysis.factors import _fit
from xc.analysis.v1 import season
from xc.analysis.x1 import ridge_lapse
from xc.analysis.x2 import project, shear
from xc.analysis.x3 import _complete, percentile
from xc.weather.profile import interpolate
from xc.weather.points import load_points
from xc.pipeline.backfill import load

FIELDS = ("speed", "inland", "ridge_lapse", "shear_ms_km", "abs_along_ms")


def features(profile, bearing):
    u, v = (profile[5000][k] for k in ("wind_u","wind_v"))
    if None in (u, v, ridge_lapse(profile), shear(profile)):
        return None
    along, inland = project(u, v, bearing)
    return dict(speed=hypot(u, v), inland=inland, ridge_lapse=ridge_lapse(profile),
                shear_ms_km=shear(profile), abs_along_ms=abs(along))


def records(root, reports):
    bearing = load_points()[0]["santa_barbara"]["ridge_bearing_deg"]
    for path in sorted(Path(root).glob("*/*.json.gz")):
        for day, sites in load(path).items():
            if day not in reports:
                continue
            r = features(interpolate(sites["santa_barbara"]["profile"]), bearing)
            if r:
                yield dict(r, day=day, **reports[day])


def label(km):
    return None if km is None else int(km > 100)


def score(history, targets, calendar=False):
    """Fit only earlier seasons. The internal logistic score is uncalibrated."""
    if len({r["day"] for r in history}) != len(history):
        raise ValueError("duplicate day")
    year, = {season(r["day"]) for r in targets}
    prior = [r for r in history if season(r["day"]) < year]
    train = [dict(r,event=label(r["km"])) for r in prior if r.get("km") is not None]
    if min(sum(r["event"] == c for r in train) for c in (0,1)) < 10:
        return None
    fitted = _fit(train, prior + targets, [] if calendar else list(FIELDS))
    reference = sorted(fitted[:len(prior)])
    return [percentile(reference, p) for p in fitted[len(prior):]]


def replay(rows, omit=None):
    """Screen against all weather days, then evaluate known outcomes separately."""
    output = {}
    for year in range(2024, 2028):
        test = sorted((r for r in rows if season(r["day"]) == year and r["day"] != omit
                       and r.get("baseline") is not None), key=lambda r:r["day"])
        if not test:
            continue
        result = {}
        for name, values in [("xc", [r["baseline"] for r in test]),
                             ("calendar", score(rows, test, True)), ("ridge", score(rows, test))]:
            if values is None:
                continue
            ranked = [r for r, _ in sorted(zip(test,values), key=lambda pair:-pair[1])]
            observed = [r for r in ranked if r["km"] is not None]
            top = ranked[:round(len(test)/10)]
            result[name] = dict(days=len(test), events=sum(bool(label(r["km"])) for r in ranked),
                                alerts=len(top), hits=sum(bool(label(r["km"])) for r in top),
                                unknown=sum(r["km"] is None for r in top),
                                top10_observed=sum(label(r["km"]) for r in observed[:10]),
                                record_rank=next((i for i,r in enumerate(ranked,1)
                                                  if r["day"]=="2026-12-06"), None))
        output[year] = result
    return output


if __name__ == "__main__":
    import sys
    from xc.analysis.n1 import archive
    root, flights, public = map(Path, sys.argv[1:])
    weather, outcomes = archive(root, flights, "2026-12-12")
    reports = {}
    for r in weather:
        day = r["day"]
        path = public/f"{day}.json"
        if _complete(r) and path.exists():
            reports[day] = dict(km=outcomes.get(day,{}).get("best_triangle_km"),
                                baseline=json.loads(path.read_text())["xc_percentile"]["value"])
    rows = list(records(root, reports))
    print(json.dumps([replay(rows), replay(rows, "2026-12-06")]))
