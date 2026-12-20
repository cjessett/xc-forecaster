"""Compare continuous km forecasts and threshold rankings on identical days."""
from collections import Counter
import json
from math import cos, sin, tau
from pathlib import Path
import sys
from statistics import median

from xc.analysis.d1 import fit
from xc.analysis.exceptional import FIELDS, label
from xc.analysis.factors import _fit
from xc.analysis.v1 import season
from xc.forecast.calendar_fill import calendar
from xc.forecast.synoptic import FIELDS as SYNOPTIC, contrasts
from xc.verification.distance_rank import GFS, outcomes, read_issue
from xc.verification.morning import fraction, paired


def scores(train, rows, fields, continuous):
    if not continuous:
        target = [dict(r,event=(label(r["km"])+min(1,r["km"]/100))/2) for r in train]
        return _fit(target,rows,fields), None
    model = fit(train, levels=(.5,.9), features=("sine","cosine",*fields))
    median, upper = zip(*(model(r) for r in rows))
    return upper, median


def evaluate(data, fields, omit=None, *, variants=None):
    rows = []
    for r in sorted(data,key=lambda x:x["day"]):
        if r["day"] != omit:
            angle = tau*(int(r["day"][5:7])-1)/12
            rows.append(dict(r,sine=sin(angle),cosine=cos(angle)))
    if len({r["day"] for r in rows}) != len(rows):
        raise ValueError("duplicate day")
    methods = variants
    if methods is None:
        methods = {"calendar":((),True), "base":(fields,False), "km":(fields,True),
                   "weather":(fields+SYNOPTIC,False), "joint":(fields+SYNOPTIC,True)}
        # Exploratory one-at-a-time comparisons added after the main experiment.
        methods.update({k:(fields+(k,),False) for k in SYNOPTIC})
    totals = {k:Counter() for k in methods}
    events, folds = {}, []
    for year in range(2024,2028):
        train = [r for r in rows if season(r["day"]) < year and r["km"] is not None]
        test = [r for r in rows if season(r["day"]) == year]
        recorded = [i for i,r in enumerate(test) if r["km"] is not None]
        n = sum(label(r["km"]) for r in train)
        if len(train)<40 or min(n,len(train)-n)<5 or len(recorded)<10:
            raise ValueError(f"unsupported season {year}")
        fold = dict(year=year, training=len(train), recorded=len(recorded), unknown=len(test)-len(recorded))
        folds.append(fold)
        for name,(keys,continuous) in methods.items():
            raw, median = scores(train, train+test, keys, continuous)
            cutoff = sorted(raw[:len(train)])[3*len(train)//4]
            pred = raw[len(train):]
            picks = set(sorted(recorded,key=lambda i:-pred[i])[:10])
            t = totals[name]
            fold[name] = sum(label(test[i]["km"]) for i in picks)
            for i,r in enumerate(test):
                flag = pred[i] >= cutoff
                km = r["km"]
                if km is None:
                    t["unknown_alerts"] += int(flag)
                    continue
                t["days"] += 1
                if continuous:
                    t["absolute"] += abs(km-median[len(train)+i])
                    diff = km-pred[i]
                    t["pinball"] += max(.9*diff,-.1*diff)
                    t["covered"] += int(diff <= 0)
                if label(km):
                    events.setdefault(r["day"],{})[name] = (flag,i in picks)
                    t["hits"] += int(flag)
                    t["top"] += int(i in picks)
                else:
                    t["false"] += int(flag)
    result = {}
    for k,t in totals.items():
        result[k] = dict(recall=fraction(t["hits"],len(events)),top=t["top"],
                         false=t["false"],unknown=t["unknown_alerts"],
                         gain=[paired([(d,v[k][j],v["base"][j]) for d,v in events.items()]) for j in (0,1)])
        if methods[k][1]:
            result[k].update({v:t[v]/t["days"] for v in ("absolute","pinball","covered")})
    return dict(folds=folds,results=result)


def patterns(rows):
    """Descriptive, never used to fit or choose a cutoff."""
    held = [r for r in rows if 2024 <= season(r["day"]) <= 2027]
    result = {}
    for event, key in ((1,"event"),(0,"other"),(None,"unknown")):
        group = [r for r in held if label(r["km"]) == event]
        result[key] = dict(days=len(group), depression=sum(r["closure"] > 0 for r in group),
                           medians={k:median(r[k] for r in group) for k in SYNOPTIC if group})
    result["dec6"] = next(({k:r[k] for k in SYNOPTIC} for r in held if r["day"] == "2026-12-06"),None)
    return result


def main(inputs, synoptic, flights):
    best = outcomes(flights)
    known = {d for d in Path("config/profile-days.txt").read_text().splitlines() if d >= "2021-07-01"}
    wanted = sorted(known | set(list(calendar())[::10]))
    for source, fields in (("HRRR", FIELDS), ("GFS", GFS)):
        rows = []
        for d in wanted:
            base = read_issue(inputs/source/f"{d}.json",source)
            pair = json.loads((synoptic/source/f"{d}.json").read_text())
            extra = contrasts(source,d,pair)
            rows.append(dict(base,km=best[d] if d in known else None,**extra))
        for omitted in (None,"2026-12-06"):
            print(json.dumps(dict(source=source,omit=omitted,patterns=patterns(rows) if omitted is None else None,
                                  **evaluate(rows,fields,omitted))))


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
