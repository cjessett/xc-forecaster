"""Compare fixed wind and instability interactions on archived issue dates."""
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
from xc.publish.outlook import KEYS, history
from xc.verification.leads import assess, read
from xc.verification.morning import paired
from xc.verification.profiles import variants

GROUPS = ("light_steep","light_shallow","strong_steep","strong_shallow")
SLOPES = ("wind_excess","drop_excess","interaction")


def transform(source,train,test):
    drop = {"HRRR":"ridge_lapse","GFS":"cooling"}[source]
    x,y = (median(r[k] for r in train) for k in ("speed",drop))

    def extend(r):
        w,d = r["speed"]-x,r[drop]-y
        if not all(map(isfinite,(w,d))):
            raise ValueError("invalid pattern predictors")
        group = GROUPS[2*int(w>=0)+int(d<0)]
        return dict(r,group=group,wind_excess=max(0,w),drop_excess=max(0,d),
                    interaction=w*d,**{k:int(group==k) for k in GROUPS})

    return list(map(extend,train)),list(map(extend,test))


def compare(source,reference,targets):
    parent = "live" if source=="HRRR" else "small"
    keys = variants(source)["base" if parent=="live" else parent][0]
    methods = dict(calendar=(),live=KEYS[source])
    methods[parent] = keys
    methods.update(groups=keys+GROUPS,slopes=keys+SLOPES)
    cells = {k:Counter() for k in GROUPS}
    flags = {}
    folds = {}

    def fold(train,test):
        train,test = transform(source,train,test)
        drop = "ridge_lapse" if source=="HRRR" else "cooling"
        folds[season(test[0]["day"])] = dict(
            wind=median(r["speed"] for r in train),drop=median(r[drop] for r in train),
            events=Counter(r["group"] for r in test if label(r["km"])),
            recorded=Counter(r["group"] for r in test if r["km"] is not None))
        for r in test:
            cells[r["group"]][{1:"events",0:"other",None:"unknown"}[label(r["km"])]] += 1
        return train,test

    report = assess(reference,targets,methods,transform=fold,diagnostics=flags)
    for method in ("groups","slopes"):
        pairs = [(d,v[method],v[parent]) for d,v in flags.items()]
        report["results"][method].update(recovered=sum(a and not b for _,a,b in pairs),
                                         lost=sum(b and not a for _,a,b in pairs),
                                         difference=paired(pairs))
    for year,fold_result in folds.items():
        fold_result["hits"] = {m:sum(v[m] for d,v in flags.items() if season(d)==year)
                               for m in methods}
    return dict(report,cells=cells,folds=folds)


def main(cal,syn,windows,folder):
    for source,offsets in OFFSETS.items():
        reference = history(source)
        original = [r for r in load(source,cal,syn,windows) if season(r["day"])>=2024]
        labels = {r["day"]:r["km"] for r in original}
        if sorted(labels)!=days():
            raise ValueError("unexpected cohort")
        for offset in offsets:
            targets = original if offset==(0 if source=="HRRR" else 3) else read(source,offset,folder,labels)
            if len(targets)!=len(labels):
                raise ValueError("missing lead input")
            result = compare(source,reference,targets)
            sensitivity = compare(source,reference,[r for r in targets if r["day"]!="2026-12-06"])
            print(json.dumps(dict(source=source,offset=offset,**result,
                                  omit={k:v["recall"]["n"] for k,v in sensitivity["results"].items()}),
                             allow_nan=False),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
