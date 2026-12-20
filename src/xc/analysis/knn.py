"""Matched forecast-only nearest neighbor experiment. No live score changes."""
from collections import Counter
import json
from math import cos, isfinite, sin, sqrt, tau
from pathlib import Path
from statistics import pstdev
import sys

from xc.analysis.exceptional import label
from xc.analysis.v1 import season
from xc.forecast import synoptic, window
from xc.forecast.calendar_fill import calendar
from xc.publish.outlook import KEYS, history
from xc.verification.distance_rank import read_issue
from xc.verification.morning import fraction, paired
from xc.verification.synoptic import scores


def target(km):
    return (label(km) + min(1,km/100))/2


def neighbors(train, keys):
    """Freeze distance scaling before the test season. Exclude self in reference ranks."""
    scales = [pstdev(r[k] for r in train) or 1 for k in keys]

    def vector(r):
        return tuple(r[k]/s for k,s in zip(keys,scales))

    pool = [(vector(r),r["day"],r["km"]) for r in train]

    def closest(row, count=20):
        x = vector(row)
        return sorted((sqrt(sum((a-b)**2 for a,b in zip(x,y))/len(x)), day, km)
                      for y,day,km in pool if day != row["day"])[:count]
    return closest


def predict(matches, k=15, weighted=True):
    if len(matches)<k or k<1:
        raise ValueError("insufficient neighbors")
    selected = matches[:k]
    weights = [1/max(.1,d) if weighted else 1 for d,_,_ in selected]
    total = sum(weights)
    pairs = sorted((km,w) for (_,_,km),w in zip(selected,weights))

    def quantile(q):
        mass = 0
        for km,w in pairs:
            mass += w
            if mass >= q*total:
                return km
        return pairs[-1][0]

    return dict(score=sum(w*target(km) for km,w in pairs)/total,
                median=quantile(.5), upper=quantile(.9), best=pairs[-1][0],
                events=sum(label(km) for km,_ in pairs), nearest=selected[0][0],
                effective=total**2/sum(w*w for w in weights))


def vectors(source):
    keys = KEYS[source]
    basic = ("speed","ridge_lapse") if source=="HRRR" else ("speed","cooling","cooling_500")
    return dict(current=keys, simple=basic, seasonal=keys+("sin","cos"),
                pressure=keys+("gradient",), evolution=keys+("rise","floor"),
                corridor=keys+("strengthening","peak","coast"),
                **{"omit_"+k:tuple(j for j in keys if j!=k) for k in keys})


def forecasts(train, test, source):
    keys = KEYS[source]
    rows = train+test
    for name, fields in (("live",keys),("calendar",())):
        yield name, [dict(score=v) for v in scores(train,rows,fields,False)[0]]
    for name, fields in vectors(source).items():
        if name not in ("current","seasonal"):
            yield "fit_"+name, [dict(score=v) for v in scores(train,rows,fields,False)[0]]
        closest = neighbors(train,fields)
        sets = [closest(row) for row in rows]
        yield name, [predict(s) for s in sets]
        if name=="current":
            yield "upper_only", [dict(score=predict(s)["upper"]) for s in sets]
            for k in (10,15,20):
                for weighted in (False,True):
                    if k==15 and weighted:
                        continue
                    yield f"k{k}_{weighted}", [predict(s,k,weighted) for s in sets]


def evaluate(data, source, omit=None):
    rows = sorted([r for r in data if r["day"]!=omit],key=lambda r:r["day"])
    if len({r["day"] for r in rows})!=len(rows):
        raise ValueError("duplicate day")
    totals, events, folds = {}, {}, []
    for year in range(2024,2028):
        train = [r for r in rows if season(r["day"])<year and r["km"] is not None]
        test = [r for r in rows if season(r["day"])==year]
        known = [i for i,r in enumerate(test) if r["km"] is not None]
        n = sum(label(r["km"]) for r in train)
        if len(train)<40 or min(n,len(train)-n)<5 or len(known)<10:
            raise ValueError("unsupported season")
        fold = {}
        folds.append(fold)
        for name, values in forecasts(train,test,source):
            if not all(isfinite(p["score"]) for p in values):
                raise ValueError("invalid score")
            t = totals.setdefault(name,Counter())
            cut = sorted(p["score"] for p in values[:len(train)])[3*len(train)//4]
            pred = values[len(train):]
            top = set(sorted(known,key=lambda i:-pred[i]["score"])[:10])
            fold[name] = sum(label(test[i]["km"]) for i in top)
            for i,(r,p) in enumerate(zip(test,pred,strict=True)):
                alert = p["score"]>=cut
                km = r["km"]
                if km is None:
                    t["unknown"] += alert
                    continue
                if label(km):
                    events.setdefault(r["day"],{})[name] = (alert,i in top)
                    t["hits"] += alert
                else:
                    t["false"] += alert
                if "upper" in p:
                    t["n"] += 1
                    t["mae"] += abs(km-p["median"])
                    t["loss"] += max(.9*(km-p["upper"]),.1*(p["upper"]-km))
                    t["coverage"] += km<=p["upper"]
                    t["effective"] += p["effective"]
    report = {}
    for name,t in totals.items():
        report[name] = dict(recall=fraction(t["hits"],len(events)),false=t["false"],unknown=t["unknown"],
                            top=[f[name] for f in folds],
                            change=[paired([(d,e[name][i],e["live"][i]) for d,e in events.items()])
                                    for i in (0,1)])
        if t["n"]:
            report[name].update({k:t[k]/t["n"] for k in ("mae","loss","coverage","effective")})
    return report


def load(source, root, patterns, windows):
    known = {r["day"]:r for r in history(source)}
    rows = []
    for day in sorted(known.keys() | set(list(calendar())[::10])):
        base = read_issue(root/source/f"{day}.json",source)
        pair = json.loads((patterns/source/f"{day}.json").read_text())
        base.update(synoptic.contrasts(source,day,pair))
        frames = [json.loads((windows/source/f"{day}-{i}.json").read_text()) for i in (0,1)]
        for i,frame in enumerate(frames):
            window.validate(frame,source,day,i)
        base.update(window.features(base,*frames))
        angle = tau*(int(day[5:7])-1)/12
        row = dict(base,km=None,sin=sin(angle),cos=cos(angle))
        row.update(known.get(day,{}))
        rows.append(row)
    return rows


if __name__ == "__main__":
    for source in KEYS:
        data = load(source,*map(Path,sys.argv[1:]))
        for omit in (None,"2026-12-06"):
            print(json.dumps(dict(source=source,omit=omit,results=evaluate(data,source,omit))),flush=True)
