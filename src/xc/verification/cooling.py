"""Matched GFS lead-time and track comparisons without further collection."""
import json
from pathlib import Path
import sys

from xc.analysis.exceptional import label
from xc.analysis.v1 import season
from xc.forecast.calendar_fill import calendar
from xc.forecast.cooling import LAGS, features
from xc.verification.distance_rank import GFS, outcomes, read_issue
from xc.verification.synoptic import evaluate


def alternatives():
    additions = {"calendar_only": (), "base": GFS, "three": GFS+("cooling_500",),
                 "interaction": GFS+("cooling_500","gradient","weak_cooling"),
                 "motion": GFS+("cooling_500","matched","approach")}
    for level in (500,700):
        for lag in LAGS[1:]:
            key = f"k{level}_{lag}"
            additions[key] = GFS+(key,)
    return {k:(v,False) for k,v in additions.items()}


def tracks(rows):
    held = [r for r in rows if season(r["day"]) >= 2024]
    result = {}
    for name, event in (("events",1), ("others",0), ("unknown",None)):
        subset = [r for r in held if label(r["km"]) == event]
        result[name] = dict(days=len(subset), matched=sum(r["matched"] for r in subset),
                            approaching=sum(r["approach"] > 0 for r in subset))
    return result


def main(inputs, synoptic, cooling, flights):
    best = outcomes(flights)
    known = {d for d in Path("config/profile-days.txt").read_text().splitlines() if d >= "2021-07-01"}
    rows = []
    for day in sorted(known | set(list(calendar())[::10])):
        base = read_issue(inputs/"GFS"/f"{day}.json","GFS")
        pair = json.loads((synoptic/"GFS"/f"{day}.json").read_text())
        samples = {lag:json.loads((cooling/f"{day}-{lag}.json").read_text()) for lag in LAGS}
        extra = features(day,pair,samples)
        rows.append(dict(base,km=best[day] if day in known else None,**extra))
    for omit in (None,"2026-12-06"):
        result = evaluate(rows,GFS,omit,variants=alternatives())
        print(json.dumps(dict(source="GFS",omit=omit,
                              tracks=tracks([r for r in rows if r["day"] != omit]),**result)))


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
