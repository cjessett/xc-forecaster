"""Matched recent deterministic wind replay. No partial cohorts between models."""
from bisect import bisect_right
from collections import Counter
import csv
from datetime import datetime
import json
from math import hypot,isclose,isfinite
from pathlib import Path
import sys

from xc.analysis.exceptional import label
from xc.analysis.factors import _fit
from xc.analysis.v1 import season
from xc.forecast.ifs_recent import AWS,dates,validate
from xc.forecast.global_replay import schedule
from xc.forecast.synoptic import contrasts
from xc.verification.synoptic import scores as watch_scores
from xc.publish.outlook import history
from xc.verification.distance_rank import read_issue
from xc.verification.morning import fraction,paired

WIND = ("speed","east","north")


def load(cal,syn,root):
    known = {r["day"]:r["km"] for r in history("GFS")}
    rows,missing = [],Counter()
    for day in dates():
        path = root/f"IFS-{day}-3.json"
        event = label(known.get(day))
        if not path.exists():
            missing[str(event)] += 1
            continue
        raw = json.loads(path.read_text())
        european = validate(day,raw)
        us = read_issue(cal/"GFS"/f"{day}.json","GFS")
        pair = json.loads((syn/"GFS"/f"{day}.json").read_text())
        cooling = contrasts("GFS",day,pair)["cooling_500"]
        stamp = max(datetime.fromisoformat(s) for s in
                    [us["available_utc"],pair[0]["available"],pair[1]["available"]])
        if not isclose(hypot(us["east"],us["north"]),us["speed"],abs_tol=.0001):
            raise ValueError("inconsistent GFS wind")
        rows.append(dict(day=day,km=known.get(day),ifs_available=raw["available_utc"],
                         mirror="AWS" if raw["url"].startswith(AWS) else "GCS",
                         gfs_available=stamp.isoformat(),cooling=us["cooling"],cooling_500=cooling,
                         east=us["east"],north=us["north"],speed=hypot(us["east"],us["north"]),
                         **{"ifs_"+k:european[k] for k in WIND}))
    return rows,missing


COLUMNS = ("day","mirror","ifs_available","gfs_available","east","north","ifs_east","ifs_north","cooling","cooling_500")
REFERENCE = Path(__file__).resolve().parents[3]/"config"/"ifs-wind.csv"


def freeze(rows,path):
    with path.open("x",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=COLUMNS,lineterminator="\n")
        writer.writeheader()
        writer.writerows({k:r[k] for k in COLUMNS} for r in rows)


def frozen(path):
    known = {r["day"]:r["km"] for r in history("GFS")}
    expected = set(dates())
    rows = []
    with path.open() as stream:
        for r in csv.DictReader(stream):
            day = r["day"]
            issue,_,cutoff,_ = schedule(day,3)
            if day not in expected or r["mirror"] not in ("AWS","GCS"):
                raise ValueError("unexpected forecast")
            expected.remove(day)
            for prefix,stamp in (("","gfs_available"),("ifs_","ifs_available")):
                if not issue<=datetime.fromisoformat(r[stamp])<=cutoff:
                    raise ValueError("invalid availability")
                for key in ("east","north"):
                    r[prefix+key] = float(r[prefix+key])
                r[prefix+"speed"] = hypot(r[prefix+"east"],r[prefix+"north"])
                if not isfinite(r[prefix+"speed"]):
                    raise ValueError("invalid wind")
            for key in ("cooling","cooling_500"):
                r[key] = float(r[key])
                if not isfinite(r[key]):
                    raise ValueError("invalid cooling")
            rows.append(dict(r,km=known.get(day)))
    return rows,Counter(str(label(known.get(d))) for d in expected)


def replay(rows):
    rows = [dict(r,event=label(r["km"])) for r in rows]
    if len({r["day"] for r in rows})!=len(rows):
        raise ValueError("duplicate date")
    european = tuple("ifs_"+k for k in WIND)
    watch = ("speed","cooling","cooling_500")
    models = {"calendar":(),"gfs":WIND,"ifs":european,"watch":watch,"combined":watch+european}
    folds,alerts = [],[]
    for year in (2026,2027):
        train = [r for r in rows if season(r["day"])<year and r["event"] is not None]
        test = sorted((r for r in rows if season(r["day"])==year),key=lambda r:r["day"])
        pos = sum(r["event"] for r in train)
        recorded = [i for i,r in enumerate(test) if r["event"] is not None]
        fold = dict(year=year,training=len(train),positives=pos,known=len(recorded),
                    events=sum(test[i]["event"] for i in recorded),unknown=len(test)-len(recorded))
        folds.append(fold)
        if len(train)<40 or min(pos,len(train)-pos)<5 or len(recorded)<10:
            continue
        if max(r["day"] for r in train)>=schedule(test[0]["day"],3)[0].date().isoformat():
            raise ValueError("training overlaps first issue")
        decisions = [dict(day=r["day"],event=r["event"]) for r in test]
        for name,fields in models.items():
            if name in ("watch","combined"):
                scores,_ = watch_scores(train,train+test,fields,False)
            else:
                scores = _fit(train,train+test,fields)
            if not all(map(isfinite,scores)):
                raise ValueError("invalid score")
            reference = sorted(scores[:len(train)])
            raw = scores[len(train):]
            for item,value in zip(decisions,raw,strict=True):
                item[name] = bisect_right(reference,value)>3*len(train)//4
            top = sorted(recorded,key=lambda i:-raw[i])[:10]
            light = sorted(recorded,key=lambda i:test[i][fields[0]])[:10] if name in ("gfs","ifs") else []
            fold[name] = dict(top=sum(test[i]["event"] for i in top),
                              light=sum(test[i]["event"] for i in light) if light else None)
        alerts.extend(decisions)
    results = {}
    for name in models:
        counts = Counter(r["event"] for r in alerts if r[name])
        base = "watch" if name in ("watch","combined") else "gfs"
        results[name] = dict(recall=fraction(counts[1],sum(r["event"]==1 for r in alerts)),
                             false=counts[0],unknown=counts[None],
                             paired_recall=paired([(r["day"],r[name],r[base])
                                                   for r in alerts if r["event"]]),
                             paired_false=paired([(r["day"],r[name],r[base])
                                                  for r in alerts if r["event"]==0]))
    return dict(folds=folds,results=results)


if __name__=="__main__":
    if len(sys.argv)>1:
        cal,syn,root,path = map(Path,sys.argv[1:])
        data,gaps = load(cal,syn,root)
        freeze(data,path)
        if frozen(path)!=(data,gaps):
            raise ValueError("round trip failed")
    else:
        data,gaps = frozen(REFERENCE)
    print(json.dumps(dict(missing=gaps,matched=len(data),all=replay(data),
                          sensitivity=replay([r for r in data if r["day"]!="2026-12-06"]))))
