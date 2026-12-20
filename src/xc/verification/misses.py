"""Audit aligned V3-distance alerts. Per-event diagnostics stay local."""
from collections import Counter
from datetime import date, timedelta
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys

from xc.analysis.exceptional import FIELDS, label
from xc.analysis.factors import _fit
from xc.analysis.v1 import season
from xc.verification.distance_rank import GFS, outcomes, read_issue
from xc.verification.morning import fraction, paired


def replay(rows, fields):
    """Freeze each threshold on prior recorded days and diagnose missed alerts."""
    if len({r["day"] for r in rows}) != len(rows):
        raise ValueError("duplicate day")
    results = {}
    for year in range(2024, 2028):
        train = [r for r in rows if season(r["day"]) < year and r["km"] is not None]
        test = [r for r in rows if season(r["day"]) == year]
        n = sum(label(r["km"]) for r in train)
        if not test or len(train) < 40 or min(n, len(train)-n) < 5:
            continue
        fit = [dict(r, event=(label(r["km"]) + min(1, r["km"]/100))/2) for r in train]
        centers = {k: median(r[k] for r in train) for k in fields}
        # Hold all other inputs constant, including month. No test labels in the design.
        probes = [dict(r, **{k: centers[k]}) for r in test for k in fields]
        scores = _fit(fit, train + test + probes, fields)
        if not all(map(isfinite, scores)):
            raise ValueError("nonfinite forecast")
        cutoff = sorted(scores[:len(train)])[3*len(train)//4]
        probes = iter(scores[len(train)+len(test):])
        for r, score in zip(test, scores[len(train):]):
            changes = {k: next(probes)-score for k in fields}
            key = max(changes, key=changes.get)
            results[r["day"]] = dict(r, alert=score >= cutoff,
                                     drag=key if changes[key] > 0 else "none")
    return results


def describe(rows, fields):
    groups = {}
    for name, event, alert in [("hit", 1, True), ("miss", 1, False), ("false", 0, True)]:
        group = [r for r in rows.values() if label(r["km"]) == event and r["alert"] == alert]
        groups[name] = dict(n=len(group), medians={
            k: round(median(r[k] for r in group), 2) for k in fields if group})
        if name == "miss":
            groups[name]["drag"] = dict(Counter(r["drag"] for r in group))
    unknown = [r for r in rows.values() if r["km"] is None]
    groups["unknown"] = dict(n=len(unknown), alerts=sum(r["alert"] for r in unknown))
    return groups


def compare(morning, three):
    days = sorted(d for d, r in morning.items() if r["km"] is not None)
    if not days or set(days) != {d for d, r in three.items() if r["km"] is not None}:
        raise ValueError("unpaired recorded days")
    cells = Counter()
    events = []
    for d in days:
        if morning[d]["km"] != three[d]["km"]:
            raise ValueError("inconsistent outcomes")
        a, b = morning[d]["alert"], three[d]["alert"]
        event = label(morning[d]["km"])
        cells[a, b, event] += 1
        if event:
            events.append((d, a, b))
    result = {}
    for name, rule in (("morning", lambda a,b: a), ("three", lambda a,b: b),
                       ("both", lambda a,b: a and b), ("either", lambda a,b: a or b)):
        hits, false = [sum(n for (a,b,y), n in cells.items() if rule(a,b) and y == target)
                       for target in (1, 0)]
        result[name] = dict(recall=fraction(hits, len(events)), false=false,
                            precision=fraction(hits, hits+false))
    return dict(days=len(days), rules=result, difference=paired(events))


def gaps(existing, first=date(2023, 10, 1), last=date(2026, 12, 12)):
    """Plan one chronological batch per source independently of flight outcomes."""
    missing = []
    while first <= last:
        if first.month not in (6, 7, 8, 9) and first.isoformat() not in existing:
            missing.append(first.isoformat())
        first += timedelta(days=1)
    return dict(count=len(missing), next_batch=missing[:10])


def main(root, morning, three):
    best = outcomes(root)
    days = {d for d in Path("config/profile-days.txt").read_text().splitlines() if d >= "2021-07-01"}
    runs = []
    for folder, source, keys in [(morning, "HRRR", FIELDS), (three, "GFS", GFS)]:
        rows = [dict(read_issue(p, source), km=best[p.stem] if p.stem in days else None)
                for p in sorted(folder.glob("????-??-??.json")) if p.stem >= "2021-07-01"]
        existing = {r["day"] for r in rows}
        print(source, "calendar gaps", json.dumps(gaps(existing)))
        if days - existing:
            raise ValueError("missing paired issue")
        runs.append(replay(rows, keys))
        print(source, json.dumps(describe(runs[-1], keys)))
    for omit in (None, "2026-12-06"):
        print(omit, json.dumps(compare(*[{d:r for d,r in run.items() if d != omit} for run in runs])))
    for d, r in sorted(runs[0].items()):
        if label(r["km"]):
            print(d, *(("hit" if run[d]["alert"] else run[d]["drag"]) for run in runs))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
