"""Audit previously collected profiles without requesting any new forecasts."""
import json
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from math import isfinite, sqrt
from pathlib import Path
from random import Random
from statistics import fmean

from xc.analysis.exceptional import FIELDS, label, records, score
from xc.analysis.n1 import archive
from xc.analysis.v1 import season
from xc.analysis.x3 import _complete
from xc.forecast.triangle_replay import cycle


def check(day, run):
    issue, lead, cutoff = cycle(day)
    if (run["day"] != day or run["source"] != "HRRR"
            or datetime.fromisoformat(run["issue_utc"]) != issue
            or datetime.fromisoformat(run["valid_utc"]) != issue + timedelta(hours=lead)
            or datetime.fromisoformat(run["cutoff_utc"]) != cutoff
            or not issue <= datetime.fromisoformat(run["available_utc"]) <= cutoff
            or not all(isfinite(run[k]) for k in FIELDS)):
        raise ValueError(f"invalid profile for {day}")


def fraction(n, total):
    """Wilson 95% interval under independent Bernoulli sampling."""
    if not total:
        return None
    p = n / total
    z = 1.96
    center = p + z*z/(2*total)
    half = z * sqrt((p*(1-p)+z*z/(4*total))/total)
    scale = 1 + z*z/total
    return dict(n=n, total=total, value=p, interval=[max(0,(center-half)/scale),
                                                    min(1,(center+half)/scale)])


def paired(events, draws=5000):
    """Difference in fixed-threshold hits per event, resampled by calendar week."""
    weeks = defaultdict(list)
    for day, issued, calendar in events:
        weeks[date.fromisoformat(day).isocalendar()[:2]].append(int(issued)-int(calendar))
    blocks = list(weeks.values())
    if len(blocks) < 2:
        return None
    rng = Random(42)
    samples = sorted(fmean(d for block in rng.choices(blocks, k=len(blocks)) for d in block)
                     for _ in range(draws))
    return dict(weeks=len(blocks), delta=fmean(d for b in blocks for d in b),
                interval=[samples[int(.025*draws)], samples[int(.975*draws)]])


def audit(history, profiles, omit=None):
    paired_events, observed, predicted = [], [], []
    counts = defaultdict(lambda: [0, 0])
    missing = failures = 0
    for y in range(2024, 2028):
        cohort = [r for r in history if season(r["day"]) == y and r.get("km") is not None
                  and r["day"] != omit]
        test = [r for r in cohort if r["day"] in profiles]
        missing += len(cohort) - len(test)
        failures += sum(label(r["km"]) for r in cohort if r["day"] not in profiles)
        if not test:
            continue
        runs = [profiles[r["day"]] for r in test]
        for r, run in zip(test, runs):
            check(r["day"], run)
        ranks = dict(issued=score(history, runs), calendar=score(history, runs, True),
                     analysis=score(history, test))
        if any(v is None for v in ranks.values()):
            raise ValueError("insufficient training support")
        for i, r in enumerate(test):
            event = label(r["km"])
            flags = {k: v[i] >= 90 for k,v in ranks.items()}
            for k, alert in flags.items():
                counts[k][event] += int(alert)
            if event:
                paired_events.append((r["day"], flags["issued"], flags["calendar"]))
        observed.extend(test)
        predicted.extend(runs)
    result = dict(verified=len(observed), missing=missing, missed_coverage_events=failures,
                  events=len(paired_events), paired=paired(paired_events), metrics={}, errors={})
    for name, (false, hits) in counts.items():
        result["metrics"][name] = dict(hits=hits, false_alerts=false,
                                       recall=fraction(hits,len(paired_events)),
                                       precision=fraction(hits,hits+false))
    if observed:
        for k in FIELDS:
            errors = [f[k]-a[k] for f,a in zip(predicted,observed)]
            result["errors"][k] = dict(bias=fmean(errors), mae=fmean(map(abs,errors)))
    return result


if __name__ == "__main__":
    root, flights, profiles = map(Path, sys.argv[1:])
    weather, outcomes = archive(root, flights, "2026-12-12")
    reports = {r["day"]: dict(km=outcomes.get(r["day"],{}).get("best_triangle_km"))
               for r in weather if _complete(r) and r["day"] >= "2019-09-28"}
    history = list(records(root, reports))
    forecasts = {p.stem: json.loads(p.read_text()) for p in profiles.glob("*.json")}
    if not forecasts:
        raise ValueError("expected extracted morning-replay/profiles")
    for omit in (None, "2026-12-06"):
        print("AUDIT", omit, json.dumps(audit(history, forecasts, omit), allow_nan=False))
