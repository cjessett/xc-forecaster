"""Compare binary and distance-assisted ranks on archived forecast issues."""
from datetime import datetime
import json
from math import isfinite
from pathlib import Path
import secrets
import sys

from xc.analysis.exceptional import FIELDS, label
from xc.analysis.factors import REVISION, _fit
from xc.analysis.v1 import season
from xc.flights.days import REGION, summarize_days
from xc.flights.parse import parse_snapshots
from xc.forecast.global_replay import schedule
from xc.verification.morning import check, fraction, paired

GFS = ("speed", "east", "north", "cooling", "change")


def read_issue(path, source):
    day = path.stem
    row = json.loads(path.read_text())
    if source == "HRRR":
        check(day, row)
    else:
        issue, hours, cutoff, _ = schedule(day, 3)
        url = (f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{issue:%Y%m%d}/00/atmos/"
               f"gfs.t00z.pgrb2.0p25.f{hours:03d}")
        if (row["source"] != "GFS" or row["day"] != day or row["url"] != url
                or not issue <= datetime.fromisoformat(row["available_utc"]) <= cutoff
                or not all(isfinite(row[k]) for k in GFS)):
            raise ValueError(f"invalid GFS issue for {day}")
    return row


def outcomes(root):
    annual = [json.loads((root / f"history-{y}.json").read_text()) for y in range(2016, 2027)]
    parsed = parse_snapshots(annual, key=secrets.token_bytes(32), source_revision=REVISION)
    return {r["day"]: r["best_triangle_km"] for r in summarize_days(parsed.flights, parsed.coverage)
            if r["site"] == REGION and r["best_triangle_km"] is not None}


def evaluate(rows, fields, omit=None):
    data = sorted((r for r in rows if r["day"] != omit), key=lambda r: r["day"])
    if len({r["day"] for r in data}) != len(data):
        raise ValueError("duplicate day")
    folds, events, alerts = [], [], []
    methods = {"calendar": (), "binary": fields, "distance": fields}
    known = [r for r in data if r["km"] is not None]
    for year in range(2024, 2028):
        unknown = [r for r in data if r["km"] is None and season(r["day"]) == year]
        train = [dict(r, event=label(r["km"])) for r in known if season(r["day"]) < year]
        test = [r for r in known if season(r["day"]) == year]
        positives = sum(r["event"] for r in train)
        if len(train) < 40 or min(positives, len(train)-positives) < 5 or len(test) < 10:
            continue
        hits = {r["day"]: {} for r in test if label(r["km"])}
        flagged = {d: {} for d in hits}
        fold = dict(year=year, train=len(train), days=len(test), events=len(hits),
                    unknown=len(unknown), alerts={})
        folds.append(fold)
        for name, keys in methods.items():
            fit = train
            if name == "distance":
                fit = [dict(r, event=(r["event"] + min(1, r["km"]/100))/2) for r in train]
            scores = _fit(fit, test + unknown + train, keys)
            if not all(map(isfinite, scores)):
                raise ValueError("invalid rank")
            # Upper quartile of earlier recorded days, fixed before the test season.
            axis = sorted(scores[-len(train):])
            threshold = axis[3*len(axis)//4]
            selected = {r["day"] for r, score in zip(test + unknown, scores) if score >= threshold}
            for day in flagged:
                flagged[day][name] = day in selected
            fold["alerts"][name] = dict(hits=len(selected & hits.keys()),
                false=sum(r["day"] in selected and not label(r["km"]) for r in test),
                unknown=sum(r["day"] in selected for r in unknown))
            picks = {test[i]["day"] for i in sorted(range(len(test)), key=lambda i: -scores[i])[:10]}
            for day in hits:
                hits[day][name] = day in picks
            fold[name] = len(picks & hits.keys())
        events.extend(hits.items())
        alerts.extend(flagged.items())
    return dict(folds=folds,
                alert_gain=paired([(d, h["distance"], h["binary"]) for d, h in alerts]),
                recall={k: fraction(sum(f[k] for f in folds), len(events)) for k in methods},
                gain={k: paired([(d, h["distance"], h[k]) for d, h in events])
                      for k in ("calendar", "binary")})


def main(root, morning, three):
    best = outcomes(root)
    days = set(Path("config/profile-days.txt").read_text().splitlines())
    if days - best.keys():
        raise ValueError("missing pinned outcomes")
    for folder, source, fields in [(morning, "HRRR", FIELDS), (three, "GFS", GFS)]:
        rows = [dict(read_issue(p, source), km=best.get(p.stem) if p.stem in days else None)
                for p in sorted(folder.glob("????-??-??.json"))]
        if {r["day"] for r in rows if r["km"] is not None and r["day"] >= "2021-07-01"} != {
                d for d in days if d >= "2021-07-01"}:
            raise ValueError("incomplete paired replay")
        for start in (["2019-09-28", "2021-07-01"] if source == "HRRR" else ["2021-07-01"]):
            cohort = [r for r in rows if r["day"] >= start]
            for omit in (None, "2026-12-06"):
                print(json.dumps(dict(source=source, start=start, omit=omit,
                                      **evaluate(cohort, fields, omit))))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
