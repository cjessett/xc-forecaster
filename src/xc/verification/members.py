"""Matched GEFS member experiment on the fixed GFS watch cohort."""
from collections import Counter
import json
from pathlib import Path
import sys

from xc.analysis.exceptional import label
from xc.forecast.members import features
from xc.publish.outlook import history
from xc.verification.agreement import inputs
from xc.verification.watch import evaluate


def matched(labels,forecasts,reference,cache):
    held = set(labels)
    ref = {r["day"] for r in reference}
    missing = {}
    for lead,expected in ((3,held|ref),(2,held)):
        absent = expected-cache[lead].keys()
        if cache[lead].keys()-expected or len(absent)>=5:
            raise ValueError("unexpected member coverage")
        missing[lead] = sorted(absent)
    keep = held & cache[3].keys() & cache[2].keys()
    names = {None:"unknown",0:"negative",1:"event"}
    def tally(days):
        return dict(Counter(names[label(labels[d])] for d in days))
    coverage = dict(missing=missing,excluded=tally(held-keep),matched=tally(keep),
                    excluded_reference=len(ref-cache[3].keys()))
    train = [dict(r,**cache[3][r["day"]]) for r in reference if r["day"] in cache[3]]
    rows = {i:{d:dict(forecasts["GFS",i][d],**cache[i][d]) for d in keep} for i in (3,2)}
    return {d:labels[d] for d in keep},rows,train,coverage


def main(cal,syn,windows,leads,root):
    labels,forecasts = inputs(cal,syn,windows,leads)
    reference = history("GFS")
    if len(labels)!=207 or len(set(labels)|{r["day"] for r in reference})!=268:
        raise ValueError("unexpected archive")
    cache = {i:{p.stem:features(p.stem,i,json.loads(p.read_text()))
                for p in (root/str(i)).glob("*.json")} for i in (3,2)}
    subset,rows,train,coverage = matched(labels,forecasts,reference,cache)
    report = dict(coverage=coverage)
    for key,omit in (("all",None),("without_dec6","2026-12-06")):
        r = evaluate(subset,rows,train,members=True,omit=omit)
        report[key] = dict(cuts=r["cuts"],results={k:r["results"][k]
                           for k in ("base","adaptive","members","members_adaptive")})
    print(json.dumps(report,allow_nan=False,sort_keys=True))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
