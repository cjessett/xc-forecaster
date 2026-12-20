"""Exploratory Santa Barbara weather ranks. See docs/results/X3.md."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from datetime import datetime
from math import isfinite
from statistics import fmean

from xc.analysis.v1 import PACIFIC, season
from xc.analysis.x1 import heating
from xc.analysis.x2 import project, shear
from xc.weather.profile import interpolate

DIRECTIONS = {"depth_m": 1, "solar_mj_m2": 1, "shear_ms_km": -1, "abs_along_ms": -1}


def daily(surface, pressure, point, triangle_km=None):
    """One retrospective weather day. No triangle is an unknown outcome."""
    heat = heating(surface, point)
    target = heat[6]["valid_utc"]  # 11 Pacific
    day = datetime.fromisoformat(target).astimezone(PACIFIC).date().isoformat()
    depths = {datetime.fromisoformat(r["valid_utc"]): r["value"] for r in surface
              if r["variable"] == "boundary_layer_depth"}
    values = [depths.get(datetime.fromisoformat(r["valid_utc"])) for r in heat[5:11]]
    column = [r for r in pressure if r["point_id"] == point["point_id"]
              and datetime.fromisoformat(r["valid_utc"]) == datetime.fromisoformat(target)]
    profile = interpolate(column) if column else {}
    wind = profile.get(5000, {})
    along, _ = project(wind.get("wind_u"), wind.get("wind_v"), point["ridge_bearing_deg"])
    return dict(day=day, depth_m=max(values) if None not in values else None,
                solar_mj_m2=heat[10]["solar_mj_m2"], shear_ms_km=shear(profile),
                abs_along_ms=abs(along) if along is not None else None, triangle_km=triangle_km)


def percentile(ordered, value):
    return 50 * (bisect_left(ordered, value) + bisect_right(ordered, value)) / len(ordered)


def _complete(row):
    return all(row.get(k) is not None and isfinite(row[k]) for k in DIRECTIONS)


def _scale(train):
    axes = {k: sorted(sign * r[k] for r in train) for k, sign in DIRECTIONS.items()}

    def score(row):
        return fmean(percentile(axes[k], sign * row[k]) for k, sign in DIRECTIONS.items())

    return score


def _recorded(row):
    return row.get("triangle_km") is not None


def _event(row):
    return int(row["triangle_km"] >= 100)


def _compare(train, test, score):
    """Compare equal-weight additive effects to the same calendar-month base rate."""
    recorded = [r for r in train if _recorded(r)]
    positives = sum(map(_event, recorded))
    if min(positives, len(recorded) - positives) < 5:
        return []
    months = defaultdict(list)
    for r in recorded:
        months[r["day"][5:7]].append(r)
    means = {m: (fmean(map(_event, group)), fmean(map(score, group)))
             for m, group in months.items() if len(group) >= 10}
    xy = [(score(r) - center, _event(r) - base)
          for m, (base, center) in means.items() for r in months[m]]
    denom = sum(x*x for x, _ in xy)
    if not denom or min(sum(y > 0 for _, y in xy), sum(y < 0 for _, y in xy)) < 5:
        return []
    slope = sum(x*y for x, y in xy) / denom
    errors = []
    for r in test:
        month = r["day"][5:7]
        if _recorded(r) and month in means:
            base, center = means[month]
            pred = min(1, max(0, base + slope * (score(r) - center)))
            errors.append(((_event(r) - base)**2, (_event(r) - pred)**2, _event(r)))
    return errors


def analyze(rows):
    """Score a single site's unique days against strictly earlier July–June seasons."""
    if len({r["day"] for r in rows}) != len(rows):
        raise ValueError("one record per day required")
    groups = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["day"]):
        groups[season(r["day"])].append(r)
    train, ranks, errors = [], [], []
    for year in sorted(groups):
        batch = groups[year]
        test = [r for r in batch if _complete(r)]
        score = _scale(train) if len(train) >= 30 else None
        reference = sorted(map(score, train)) if score else []
        by_month = defaultdict(list)
        if score:
            for r in train:
                by_month[r["day"][5:7]].append(score(r))
            for values in by_month.values():
                values.sort()
            errors.extend(_compare(train, test, score))
        for r in batch:
            month = by_month[r["day"][5:7]]
            s = score(r) if score and _complete(r) else None
            ranks.append(dict(day=r["day"], reference_days=len(train), month_days=len(month),
                              atmosphere_percentile=percentile(reference, s) if s is not None else None,
                              month_percentile=percentile(month, s)
                              if s is not None and len(month) >= 20 else None))
        train.extend(test)
    matched = defaultdict(lambda: ([], []))
    for r in train:
        if _recorded(r):
            matched[r["day"][:7]][_event(r)].append(r)
    contrasts = []
    for month, (ordinary, exceptional) in sorted(matched.items()):
        if ordinary and exceptional:
            differences = {k: fmean(r[k] for r in exceptional) - fmean(r[k] for r in ordinary)
                           for k in DIRECTIONS}
            contrasts.append(dict(month=month, ordinary=len(ordinary), exceptional=len(exceptional),
                                  difference=differences))
    events = sum(e[2] for e in errors)
    result = dict(evaluated_days=len(errors), events=events, seasonal_brier=None,
                  additive_brier=None, improved=None)
    if min(events, len(errors) - events) >= 5:
        base, model = [fmean(e[i] for e in errors) for i in (0, 1)]
        result.update(seasonal_brier=base, additive_brier=model, improved=model < base)
    return dict(ranks=ranks, contrasts=contrasts, comparison=result, covered_days=len(train),
                excluded_days=len(rows) - len(train))
