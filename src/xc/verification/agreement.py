"""Compare only forecasts available at each successive 08 Pacific decision."""
from bisect import bisect_right
from collections import Counter
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys

from xc.analysis.exceptional import label
from xc.analysis.knn import load
from xc.analysis.v1 import season
from xc.forecast.leads import OFFSETS, days
from xc.publish.outlook import KEYS, history, timing
from xc.verification.leads import read
from xc.verification.morning import fraction, paired
from xc.verification.profiles import variants
from xc.verification.synoptic import scores


def margins(train,test,keys):
    raw,_ = scores(train,train+test,keys,False)
    if not all(map(isfinite,raw)):
        raise ValueError("invalid score")
    ref = sorted(raw[:len(train)])
    needed = 3*len(train)//4+1
    return [(bisect_right(ref,v)-needed,v) for v in raw[len(train):]]


def combine(values,offset):
    """Each entry gives an alert margin and ranking key."""
    if offset not in range(14):
        raise ValueError("three daily runs required")
    def get(name,d):
        if d<offset:
            raise ValueError("later forecast")
        return values[name,d]

    def add(name,value):
        result[name] = (value,value)

    result = dict(calendar=get("calendar",offset),full=get("full",offset),
                  latest=get("small",offset))
    a,b,c = (get("small",offset+i)[0] for i in range(3))
    add("vote",median((a,b,c)))
    add("mean",(a+b+c)/3)
    add("recent",(3*a+2*b+c)/6)
    if offset<=1:
        result["hrrr"] = get("hrrr",offset)
        result["prior"] = get("small",3)
        h = result["hrrr"][0]
        x,y = get("small",3)[0],get("small",2)[0]
        add("either_gfs",max(x,y))
        add("both_gfs",min(x,y))
        add("confirm",min(x,y,h))
        add("majority",median((x,y,h)))
        add("blend",(x+y+h)/3)
        if offset==0:
            add("local_mean",(h+get("hrrr",1)[0])/2)
    return result


def inputs(cal,syn,windows,folder):
    labels, forecasts = {}, {}
    for source,offsets in OFFSETS.items():
        original = [r for r in load(source,cal,syn,windows) if season(r["day"])>=2024]
        outcomes = {r["day"]:r["km"] for r in original}
        if sorted(outcomes)!=days() or (labels and labels!=outcomes):
            raise ValueError("inconsistent cohort")
        labels = outcomes
        for offset in offsets:
            rows = original if offset==(0 if source=="HRRR" else 3) else read(source,offset,folder,labels)
            by_day = {r["day"]:r for r in rows}
            if len(rows)!=len(labels) or by_day.keys()!=labels.keys():
                raise ValueError("missing or duplicate forecast")
            forecasts[source,offset] = by_day
    return labels,forecasts


def predictions(labels,forecasts):
    references = {source:history(source) for source in KEYS}
    if {r["day"]:r["km"] for r in references["HRRR"]}!={r["day"]:r["km"] for r in references["GFS"]}:
        raise ValueError("unaligned training histories")
    result = {d:{} for d in sorted(labels)}
    for year in range(2024,2028):
        targets = [d for d in result if season(d)==year]
        for (source,offset),rows in forecasts.items():
            train = [r for r in references[source] if season(r["day"])<year]
            n = sum(label(r["km"]) for r in train)
            if len(train)<40 or min(n,len(train)-n)<5:
                raise ValueError("insufficient training")
            if max(r["day"] for r in train)>=timing(source,min(targets),offset)[0].date().isoformat():
                raise ValueError("overlapping issue")
            methods = {"hrrr":KEYS[source]} if source=="HRRR" else {
                "small":variants(source)["small"][0],"full":KEYS[source],"calendar":()}
            for name,keys in methods.items():
                values = margins(train,[rows[d] for d in targets],keys)
                for day,value in zip(targets,values,strict=True):
                    result[day][name,offset] = value
    return result


def evaluate(labels,forecasts,offset,omit=None):
    table = {d:combine(forecasts[d],offset) for d in sorted(labels) if d!=omit}
    methods = next(iter(table.values())).keys()
    totals = {k:Counter() for k in methods}
    swaps = {k:[] for k in methods}
    cells = {}
    folds = {}
    for year in range(2024,2028):
        test = [d for d in table if season(d)==year]
        recorded = [d for d in test if labels[d] is not None]
        if len(recorded)<10:
            raise ValueError("unsupported test season")
        for k in methods:
            picks = sorted(recorded,key=lambda d:-table[d][k][1])[:10]
            totals[k]["top"] += sum(label(labels[d]) for d in picks)
        folds[year] = Counter()
        for d in test:
            event = label(labels[d])
            flags = {k:v[0]>=0 for k,v in table[d].items()}
            for k,flag in flags.items():
                totals[k][{1:"hits",0:"false",None:"unknown"}[event]] += int(flag)
                if event:
                    base = "latest"
                    if k in ("hrrr","confirm","majority","blend","local_mean"):
                        base = "hrrr"
                    elif k in ("prior","either_gfs","both_gfs"):
                        base = "prior"
                    swaps[k].append((d,flag,flags[base]))
                    folds[year][k] += int(flag)
            if offset<=1:
                signature = "".join("1" if forecasts[d][k][0]>=0 else "0"
                                    for k in (("small",3),("small",2),("hrrr",offset)))
                cells.setdefault(signature,Counter())[{1:"events",0:"other",None:"unknown"}[event]] += 1
    results = {}
    for k,t in totals.items():
        pairs = swaps[k]
        results[k] = dict(recall=fraction(t["hits"],len(pairs)),false=t["false"],
                          unknown=t["unknown"],top=t["top"],
                          gained=sum(a and not b for _,a,b in pairs),
                          lost=sum(b and not a for _,a,b in pairs),difference=paired(pairs))
    if offset<=1:
        for k in ("majority","blend"):
            pairs = [(d,a,table[d]["prior"][0]>=0) for d,a,_ in swaps[k]]
            results[k]["vs_prior"] = dict(gained=sum(a and not b for _,a,b in pairs),
                                           lost=sum(b and not a for _,a,b in pairs),
                                           difference=paired(pairs))
    return dict(offset=offset,results=results,folds=folds,cells=cells)


def main(*paths):
    labels,rows = inputs(*paths)
    values = predictions(labels,rows)
    for d in range(14):
        report = evaluate(labels,values,d)
        sensitivity = evaluate(labels,values,d,"2026-12-06")
        report["omit"] = {k:v["recall"]["n"] for k,v in sensitivity["results"].items()}
        print(json.dumps(report,allow_nan=False),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
