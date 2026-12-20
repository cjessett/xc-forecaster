"""Offline matched profile comparisons. Print only aggregate outcomes."""
import json
from pathlib import Path
from statistics import median
import sys

from xc.analysis.exceptional import label
from xc.analysis.knn import load
from xc.analysis.v1 import season
from xc.forecast.profiles import features
from xc.publish.outlook import KEYS
from xc.verification.misses import replay
from xc.verification.synoptic import evaluate

GROUPS = dict(cap=("inversion","base_agl"), lapse=("low_lapse","upper_lapse"),
              moisture=("rh850","rh700"), heating=("solar","heat"))
ALL = sum(GROUPS.values(), ())


def variants(source):
    keys = KEYS[source]
    methods = {"base":(keys,False),"calendar":((),False)}
    if source == "GFS":
        methods["small"] = (("speed","cooling","cooling_500"),False)
    for name, group in dict(GROUPS,combined=ALL,interaction=("interaction",)).items():
        methods[name] = (keys+group,False)
    return methods


def bands(rows):
    result = {}
    for low, high in ((-1,70),(70,80),(80,90),(90,100),(100,float("inf"))):
        subset = [r for r in rows if r["km"] is not None and low < r["km"] <= high
                  and 2024 <= season(r["day"]) <= 2027]
        result[str(high)] = dict(n=len(subset), caps=sum(r["inversion"]>0 for r in subset),
                                 medians={k:round(median(r[k] for r in subset),2)
                                          for k in ALL if subset})
    return result


def events(rows, keys):
    return {day for day,r in replay(rows,keys).items() if r["alert"] and label(r["km"])}


def compare(source, rows):
    methods = variants(source)
    report = evaluate(rows,KEYS[source],variants=methods)
    previous = events(rows,KEYS[source])
    for name,(keys,_) in methods.items():
        if not keys:
            continue
        current = events(rows,keys)
        result = report["results"][name]
        if len(current) != result["recall"]["n"]:
            raise ValueError("inconsistent alert replay")
        result.update(rescued=len(current-previous),lost=len(previous-current))
    report["bands"] = bands(rows)
    return report


def inputs(source, calendar, patterns, windows, profiles):
    rows = load(source,calendar,patterns,windows)
    if len(rows)!=268 or {p.stem for p in (profiles/source).glob("*.json")} != {r["day"] for r in rows}:
        raise ValueError("unmatched profile cohort")
    for r in rows:
        path = profiles/source/(r["day"]+".json")
        r.update(features(source,r["day"],json.loads(path.read_text())))
        r["interaction"] = r["low_lapse"]/(1+r["speed"])
    return rows


def overlap(morning, three):
    """Post hoc diagnostic at the morning cutoff only."""
    a = replay(morning,KEYS["HRRR"])
    b = replay(three,variants("GFS")["small"][0])
    if a.keys()!=b.keys() or any(a[d]["km"]!=b[d]["km"] for d in a):
        raise ValueError("unmatched outcomes")
    result = {}
    for name,pick in (("either",any),("both",all)):
        flags = [label(a[d]["km"]) for d in a if pick((a[d]["alert"],b[d]["alert"]))]
        result[name] = dict(hits=flags.count(1),false=flags.count(0),unknown=flags.count(None))
    return result


if __name__ == "__main__":
    samples = {}
    for source in KEYS:
        rows = inputs(source,*map(Path,sys.argv[1:]))
        samples[source] = rows
        for omit in (None,"2026-12-06"):
            report = compare(source,[r for r in rows if r["day"] != omit])
            print(json.dumps(dict(source=source,omit=omit,**report),allow_nan=False),flush=True)
    print(json.dumps(dict(overlap=overlap(samples["HRRR"],samples["GFS"]))))
