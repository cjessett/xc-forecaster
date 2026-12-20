"""Test fixed reference fits at each site's issued horizon. No pooled events."""
from collections import Counter
import json
from math import isfinite
from pathlib import Path
import secrets
import sys

from xc.analysis.exceptional import label
from xc.analysis.knn import load
from xc.analysis.v1 import season
from xc.flights.days import REGION, summarize_days
from xc.flights.parse import parse_snapshots
from xc.forecast.leads import FRESH, OFFSETS, days, validate
from xc.publish.outlook import KEYS, history
from xc.verification.morning import fraction, paired
from xc.verification.profiles import variants
from xc.verification.synoptic import scores

REVISION = "25568668cbddf22a1d2d6fa7d7cb11b45afa7212"


def later(path):
    parsed = parse_snapshots([],json.loads(path.read_text()),key=secrets.token_bytes(32),
                             source_revision=REVISION)
    rows = summarize_days(parsed.flights,parsed.coverage)
    result = {r["day"]:r["best_triangle_km"] for r in rows
              if r["site"]==REGION and r["day"] in FRESH}
    if set(result)!=set(FRESH):
        raise ValueError("incomplete Ridgecast snapshot")
    return result


def assess(reference, targets, methods, *, shortlist=True, transform=None, diagnostics=None):
    """Fit on original offset only. Target rows never enter calibration."""
    if len({r["day"] for r in targets})!=len(targets):
        raise ValueError("duplicate forecast")
    totals = {k:Counter() for k in methods}
    events = {}
    for year in sorted({season(r["day"]) for r in targets}):
        test = sorted((r for r in targets if season(r["day"])==year),key=lambda r:r["day"])
        train = [r for r in reference if season(r["day"])<year and r["km"] is not None]
        n = sum(label(r["km"]) for r in train)
        if len(train)<40 or min(n,len(train)-n)<5:
            raise ValueError("insufficient support")
        if max(r["day"] for r in train)>=min(r.get("issue",r["day"])[:10] for r in test):
            raise ValueError("reference overlaps issue")
        if transform is not None:
            train,test = transform(train,test)
        recorded = [i for i,r in enumerate(test) if r["km"] is not None]
        if shortlist and len(recorded)<10:
            raise ValueError("insufficient shortlist")
        for name, keys in methods.items():
            raw,_ = scores(train,train+test,keys,False)
            if not all(map(isfinite,raw)):
                raise ValueError("invalid score")
            cut = sorted(raw[:len(train)])[3*len(train)//4]
            pred = raw[len(train):]
            top = set(sorted(recorded,key=lambda i:-pred[i])[:10]) if shortlist else set()
            for i,r in enumerate(test):
                flag = pred[i]>=cut
                event = label(r["km"])
                if event:
                    events.setdefault(r["day"],{})[name] = flag
                    totals[name]["top"] += int(i in top)
                totals[name][{None:"unknown",0:"false",1:"hits"}[event]] += int(flag)
    if diagnostics is not None:
        diagnostics.update(events)
    counts = Counter(label(r["km"]) for r in targets)
    result = {}
    for name,t in totals.items():
        result[name] = dict(recall=fraction(t["hits"],counts[1]),false=t["false"],
                            unknown=t["unknown"],top=t["top"] if shortlist else None,
                            gain={base:paired([(d,v[name],v[base]) for d,v in events.items()])
                                  for base in ("calendar","live") if base in methods})
    return dict(events=counts[1],negative=counts[0],unknown=counts[None],results=result)


def read(source,offset,folder,labels):
    rows = []
    for day,km in labels.items():
        path = folder/f"{source}-{offset}"/f"{day}.json"
        if not path.exists():
            continue
        row = json.loads(path.read_text())
        validate(row,source,day,offset)
        rows.append(dict(row,km=km))
    return rows


def main(cal,syn,windows,folder,recent):
    fresh = later(recent)
    for source,offsets in OFFSETS.items():
        reference = history(source)
        original = [r for r in load(source,cal,syn,windows) if season(r["day"])>=2024]
        labels = {r["day"]:r["km"] for r in original}
        if sorted(labels)!=days():
            raise ValueError("unmatched historical dates")
        methods = dict(calendar=(),live=KEYS[source])
        if source=="GFS":
            methods["small"] = variants(source)["small"][0]
        for offset in offsets:
            rows = original if offset==(0 if source=="HRRR" else 3) else read(source,offset,folder,labels)
            new = read(source,offset,folder,fresh)
            missing = labels.keys()-{r["day"] for r in rows}
            report = dict(source=source,offset=offset,missing=len(missing),
                          missing_events=sum(label(labels[d])==1 for d in missing),
                          missing_fresh=len(fresh)-len(new),
                          historical=assess(reference,rows,methods),
                          sensitivity=assess(reference,[r for r in rows if r["day"]!="2026-12-06"],methods),
                          recent=assess(reference,new,methods,shortlist=False))
            if not rows:
                raise ValueError("missing offset")
            print(json.dumps(report,allow_nan=False),flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
