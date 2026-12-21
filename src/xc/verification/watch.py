"""Day-two watch after two daily forecasts, with earlier-season cutoff selection."""
from bisect import bisect_right
from collections import Counter
import json
from math import isfinite
from pathlib import Path
from statistics import fmean, median
import sys

from xc.analysis.exceptional import label
from xc.analysis.v1 import season
from xc.forecast.ensemble_watch import features
from xc.publish.outlook import history, timing
from xc.verification.agreement import inputs
from xc.verification.morning import fraction, paired
from xc.verification.profiles import variants
from xc.verification.synoptic import scores

KEYS = variants("GFS")["small"][0]
CUTS = tuple(range(65,91,5))
EXTRAS = {"base":(),"mean":("mean_flow",),"spread":("flow_spread","temp_spread"),
          "joint":("mean_flow","flow_spread","temp_spread")}


def flag(rank,cut):
    count,n = rank
    return count>n*cut//100


def choose(past):
    known = [(rank,label(km)) for rank,km in past if km is not None]
    pos = sum(y for _,y in known)
    if len(known)<40 or pos<5:
        return 75
    options = []
    for cut in CUTS:
        hits = sum(y for rank,y in known if flag(rank,cut))
        false = sum(1-y for rank,y in known if flag(rank,cut))
        if 4*false<len(known)-pos:
            options.append((hits,-false,cut))
    return max(options)[2] if options else 90


def ranks(train,test,keys):
    raw,_ = scores(train,train+test,keys,False)
    if not all(map(isfinite,raw)):
        raise ValueError("invalid score")
    ref = sorted(raw[:len(train)])
    return [(bisect_right(ref,v),len(train)) for v in raw[len(train):]]


def diagnose(train,row):
    probes = [dict(row,**{k:median(t[k] for t in train)}) for k in KEYS]
    months = [dict(row,day=f"2020-{m:02d}-01") for m in range(1,13)]
    raw,_ = scores(train,train+[row]+probes+months,KEYS,False)
    ref = sorted(raw[:len(train)])
    start = len(train)
    values = raw[start:start+4]+[fmean(raw[-12:])]
    return {name:round(100*bisect_right(ref,value)/start,1)
            for name,value in zip(("actual",*KEYS,"month"),values,strict=True)}


def evaluate(labels,rows,reference,*,ensemble=False,omit=None,members=False):
    dates = sorted(d for d in labels if d!=omit)
    methods = EXTRAS.copy() if ensemble else {"base":()}
    if members:
        methods["members"] = ("light","strong")
    previous = {name:[] for name in methods}
    folds,diagnostics = {},[]
    flags = {}
    for year in range(2024,2028):
        train = [r for r in reference if season(r["day"])<year and r["day"]!=omit]
        test = [d for d in dates if season(d)==year]
        n = sum(label(r["km"]) for r in train)
        if len(train)<40 or min(n,len(train)-n)<5 or not test:
            raise ValueError("unsupported season")
        if max(t["day"] for t in train)>=timing("GFS",min(test),3)[0].date().isoformat():
            raise ValueError("overlapping reference")
        folds[year] = {name:choose(past) for name,past in previous.items()}
        for name,extra in methods.items():
            by_lead = {i:ranks(train,[rows[i][d] for d in test],KEYS+extra) for i in (3,2)}
            for j,d in enumerate(test):
                rank = max(by_lead[3][j],by_lead[2][j])
                decisions = flags.setdefault(d,{})
                decisions[name] = flag(rank,75)
                previous[name].append((rank,labels[d]))
                adaptive = "adaptive" if name=="base" else name+"_adaptive"
                decisions[adaptive] = flag(rank,folds[year][name])
                if name=="base":
                    decisions.update({str(q):flag(rank,q) for q in CUTS})
                    if label(labels[d]) and not decisions[name]:
                        diagnostics.append(dict(ranks=[diagnose(train,rows[i][d]) for i in (3,2)],
                                                alerts=decisions))
    result = {}
    for method in next(iter(flags.values())):
        pairs = [(d,v[method],v["base"]) for d,v in flags.items() if label(labels[d])]
        negatives = [(d,v[method],v["base"]) for d,v in flags.items() if label(labels[d])==0]
        totals = Counter(label(labels[d]) for d,v in flags.items() if v[method])
        yearly = {year:sum(a for d,a,_ in negatives if season(d)==year) for year in folds}
        result[method] = dict(recall=fraction(totals[1],len(pairs)),false=totals[0],unknown=totals[None],
                              gained=sum(a and not b for _,a,b in pairs),
                              lost=sum(b and not a for _,a,b in pairs),difference=paired(pairs),
                              yearly_false=yearly,false_difference=paired(negatives))
    if ensemble or members:
        for name in methods.keys()-{"base"}:
            key = name+"_adaptive"
            result[key]["vs_adaptive"] = {
                group: paired([(d,v[key],v["adaptive"]) for d,v in flags.items() if label(labels[d])==y])
                for group,y in (("recall",1),("false",0))}
    return dict(results=result,cuts=folds,misses=diagnostics)


def check_coverage(offset,expected,available,labels):
    missing = expected-available
    if available-expected or (missing and (offset!=2 or missing!={"2024-04-18"}
                                          or labels["2024-04-18"] is not None)):
        raise ValueError("unmatched ensemble cohort")
    return missing


def main(cal,syn,windows,leads,folder=None):
    labels,forecasts = inputs(cal,syn,windows,leads)
    rows = {i:forecasts["GFS",i] for i in (3,2)}
    reference = history("GFS")
    missing = set()
    if folder:
        for i in rows:
            cache = {p.stem:features(p.stem,i,json.loads(p.read_text()))
                     for p in (folder/str(i)).glob("*.json")}
            expected = set(labels)
            if i==3:
                expected.update(r["day"] for r in reference)
            missing.update(check_coverage(i,expected,cache.keys(),labels))
            for d,r in rows[i].items():
                if d in cache:
                    r.update(cache[d])
            if i==3:
                for r in reference:
                    r.update(cache[r["day"]])
    labels = {d:v for d,v in labels.items() if d not in missing}
    report = evaluate(labels,rows,reference,ensemble=bool(folder))
    sensitivity = evaluate(labels,rows,reference,ensemble=bool(folder),omit="2026-12-06")
    report["missing"] = sorted(missing)
    report["unknown"] = sum(km is None for km in labels.values())
    report["omit"] = {k:v["recall"]["n"] for k,v in sensitivity["results"].items()}
    print(json.dumps(report,allow_nan=False))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
