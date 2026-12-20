"""Exploratory Santa Barbara triangle-day contrasts. See docs/results/factors.md."""

import argparse
import json
import secrets
from collections import defaultdict
from math import cos, exp, hypot, sin, tau
from pathlib import Path
from random import Random
from statistics import fmean, pstdev

from xc.analysis.v1 import season
from xc.analysis.x1 import heating, ridge_lapse, stability
from xc.analysis.x2 import project, shear
from xc.analysis.x3 import daily
from xc.flights.ability import pilot_history
from xc.flights.days import REGION, summarize_days
from xc.flights.parse import parse_snapshots
from xc.pipeline.backfill import load
from xc.weather.points import load_points
from xc.weather.profile import interpolate

REVISION = "0c8c773b783cdd446e41c572e6c376b07cbb59ac"
PAIRS = [("ridge_lapse", "shear"), ("ridge_lapse", "inland"),
         ("growth", "shear"), ("ridge_lapse", "wind_change")]


def diff(after, before):
    return None if None in (after, before) else after - before


def wind(row, bearing):
    u, v = row.get("wind_u"), row.get("wind_v")
    along, cross = project(u, v, bearing)
    return (along, cross, hypot(u, v) if along is not None else None)


def features(data, extra, point):
    surface, column = data["surface"], data["profile"]
    base = daily(surface, column, point)
    heat = heating(surface, point)
    profile = interpolate(column)
    bearing = point["ridge_bearing_deg"]
    along, cross, speed = wind(profile[5000], bearing)

    def at(hour):
        return extra.get(str(hour), {}).get("levels", {}).get("5000", {})

    am, pm = (wind(at(hour), bearing) for hour in (9, 15))
    change = None if None in (*am, *pm) else hypot(pm[0]-am[0], pm[1]-am[1])
    return dict(ridge_lapse=ridge_lapse(profile), shear=shear(profile),
                lapse_850_700=stability(column)["lapse_850_700_c_km"],
                temp5000=profile[5000]["temperature"], speed=speed, inland=cross,
                east=along, abs_along=base["abs_along_ms"], depth=base["depth_m"],
                solar=base["solar_mj_m2"], sensible10=heat[5]["sensible_mj_m2"],
                top10=heat[5]["top_m_msl"], growth=diff(heat[6]["top_m_msl"], heat[4]["top_m_msl"]),
                afternoon=diff(heat[10]["top_m_msl"], heat[6]["top_m_msl"]),
                wind_change=change, speed_change=diff(pm[2], am[2]),
                inland_change=diff(pm[1], am[1]), speed15=pm[2], inland15=pm[1])


def dataset(weather, flights, extra):
    annual = [json.loads((flights / f"history-{year}.json").read_text())
              for year in range(2016, 2027)]
    parsed = parse_snapshots(annual, key=secrets.token_bytes(32), source_revision=REVISION)
    best = {r["day"]: r["best_triangle_km"] for r in summarize_days(parsed.flights, parsed.coverage)
            if r["site"] == REGION and r["best_triangle_km"] is not None}
    participation = defaultdict(list)
    for r in pilot_history(parsed.flights):
        if r["route"] == "triangle":
            participation[r["day"]].append(r["ability_rank"])
    key = "santa_barbara"
    point = load_points()[0][key]
    rows = []
    for year in range(2016, 2027):
        supplemental = load(extra / f"{year}.json.gz") if year >= 2018 else {}
        for month in range(1, 13):
            selected = sorted(d for d in best if d.startswith(f"{year}-{month:02}-"))
            if not selected:
                continue
            records = load(weather / str(year) / f"{month:02}.json.gz")
            for d in selected:
                values = features(records[d][key], supplemental.get(d, {}).get(key, {}), point)
                rows.append(dict(day=d, event=int(best[d] >= 100), pilots=len(participation[d]),
                                 best_prior=max(participation[d]), **values))
    return rows


def matched(rows, name, draws=4999):
    """Equal weight per informative year-month. Shuffle labels only inside it."""
    groups = defaultdict(list)
    for r in rows:
        if r[name] is not None:
            groups[r["day"][:7]].append(r)
    rng = Random(17)
    simulations = [0.0] * draws
    cases, controls = [], []
    n1 = n0 = 0
    for month in sorted(groups):
        group = groups[month]
        a = [r[name] for r in group if r["event"]]
        b = [r[name] for r in group if not r["event"]]
        if not a or not b:
            continue
        cases.append(fmean(a))
        controls.append(fmean(b))
        n1 += len(a)
        n0 += len(b)
        values = a + b
        total = sum(values)
        for i in range(draws):
            s = sum(rng.sample(values, len(a)))
            simulations[i] += s / len(a) - (total - s) / len(b)
    if not cases:
        return None
    observed = sum(cases) - sum(controls)
    extreme = sum(abs(v) >= abs(observed) - 1e-9 for v in simulations)
    gaps = [a-b for a, b in zip(cases, controls)]
    rng = Random(28)
    boot = sorted(fmean(rng.choices(gaps, k=len(gaps))) for _ in range(draws))
    return dict(months=len(cases), events=n1, ordinary=n0, high=fmean(cases),
                interval=[boot[int(draws*.025)], boot[int(draws*.975)]],
                low=fmean(controls), delta=observed/len(cases), p=(1+extreme)/(1+draws))


def _fit(train, test, names, interaction=False):
    """Ridge logistic regression. Standardize only on the training fold."""
    def raw(r):
        angle = tau * (int(r["day"][5:7]) - 1) / 12
        return [sin(angle), cos(angle), *(r[k] for k in names)]

    reference = list(zip(*map(raw, train)))
    scales = [(fmean(col), pstdev(col) or 1) for col in reference]

    def design(r):
        x = [(v-m)/s for v, (m, s) in zip(raw(r), scales)]
        if interaction:
            x.append(x[-2] * x[-1])
        return [1.0] + x

    x = list(map(design, train))
    y = [r["event"] for r in train]
    penalty = 5.0
    beta = [0.] * len(x[0])
    eta = [0.] * len(train)

    def sigmoid(z):
        return 1 / (1 + exp(-max(-40, min(40, z))))

    # Coordinate gradient steps with global curvature bound p*(1-p) <= 1/4.
    columns = list(zip(*x))
    denominators = [sum(v*v for v in col)/4 + (penalty if j else 0)
                    for j, col in enumerate(columns)]
    for _ in range(500):
        largest = 0
        for j, col in enumerate(columns):
            grad = sum(v * (a - sigmoid(b)) for v, a, b in zip(col, y, eta))
            step = (grad - (penalty * beta[j] if j else 0)) / denominators[j]
            beta[j] += step
            eta = [e + v*step for e, v in zip(eta, col)]
            largest = max(largest, abs(step))
        if largest < 1e-7:
            break
    else:
        raise ValueError("fit did not converge")
    return [sigmoid(sum(a*b for a, b in zip(beta, design(r)))) for r in test]


def evaluate(rows, models):
    """All candidate models use identical eligible dates in each comparison."""
    errors = defaultdict(list)
    folds = []
    for year in sorted({season(r["day"]) for r in rows}):
        train = [r for r in rows if season(r["day"]) < year]
        test = [r for r in rows if season(r["day"]) == year]
        positives = sum(r["event"] for r in train)
        if len(train) < 50 or min(positives, len(train)-positives) < 5:
            continue
        losses = {}
        for key, (names, product) in models.items():
            predictions = _fit(train, test, names, product)
            loss = [(p-r["event"])**2 for p, r in zip(predictions, test)]
            errors[key].extend(loss)
            losses[key] = fmean(loss)
        folds.append(dict(year=year, days=len(test), events=sum(r["event"] for r in test),
                          brier=losses))
    return dict(folds=folds, brier={k: fmean(v) for k, v in errors.items()})


def study(rows, draws=4999):
    names = [k for k in rows[0] if k not in ("day", "event", "pilots", "best_prior")]
    contrasts = {k: matched(rows, k, draws) for k in names}
    ordered = sorted((v["p"], k) for k, v in contrasts.items() if v)
    adjusted = 0
    for i, (p, k) in enumerate(ordered):
        adjusted = min(1, max(adjusted, p*(len(names)-i)))
        contrasts[k]["holm"] = adjusted

    common = [r for r in rows if all(r[k] is not None for k in names)]
    models = {"season": ([], False), **{k: ([k], False) for k in names}}
    for a, b in PAIRS:
        models[a+"+"+b] = ([a, b], False)
        models[a+"*"+b] = ([a, b], True)
    # Retrospective sensitivity only. Participation is unknown before launch.
    controls = ["pilots", "best_prior"]
    adjusted_models = {k: (controls + predictors, product)
                       for k, (predictors, product) in models.items()}
    speed_bins = {}
    for low, high in [(0, 5), (5, 10), (10, float("inf"))]:
        group = [r for r in rows if r["speed15"] is not None
                 and low <= r["speed15"] / 0.44704 < high]
        speed_bins[str(low)] = dict(days=len(group), events=sum(r["event"] for r in group))
    excluded = [r for r in rows if r["day"] != "2026-12-06"]
    return dict(eligible=len(common), eligible_events=sum(r["event"] for r in common),
                afternoon_bins_mph=speed_bins,
                afternoon_without_record=matched(excluded, "speed15", draws),
                contrasts=contrasts, weather=evaluate(common, models),
                participation_sensitivity=evaluate(common, adjusted_models))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("weather", "flights", "extra"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(study(dataset(args.weather, args.flights, args.extra)), indent=2))
