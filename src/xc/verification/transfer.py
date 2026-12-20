"""Cross-season comparison of training with issued versus later profiles."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
from pathlib import Path
from random import Random
import sys

from xc.analysis.exceptional import FIELDS, label, records
from xc.analysis.factors import _fit
from xc.analysis.n1 import archive
from xc.analysis.v1 import season
from xc.analysis.x3 import _complete, percentile
from xc.forecast.triangle_replay import collect
from xc.verification.morning import check


def reference(history):
    """Select without looking at flight labels. One date per ten eligible days."""
    days = sorted(r["day"] for r in history)
    rng = Random(7301)
    return {rng.choice(days[i:i+10]) for i in range(0,len(days)-9,10)}


def evaluate(history, profiles, omit=None):
    sample = reference(history)
    for day, r in profiles.items():
        check(day,r)
    results = []
    for year in range(2024,2028):
        prior = [r for r in history if season(r["day"]) < year and r["day"] in profiles
                 and r["km"] is not None and r["day"] != omit]
        cohort = sorted((r for r in history if season(r["day"]) == year and r["day"] != omit
                         and (r["day"] in sample or r["km"] is not None)),key=lambda r:r["day"])
        test = [r for r in cohort if r["day"] in profiles]
        ref = [profiles[d] for d in sorted(sample) if season(d)<year and d in profiles and d != omit]
        runs = [profiles[r["day"]] for r in test]
        observed = [i for i,t in enumerate(test) if t["km"] is not None]
        unknown = [i for i,t in enumerate(test) if t["km"] is None]
        sampled = [i for i,t in enumerate(test) if t["day"] in sample]
        labels = [label(r["km"]) for r in prior]
        fold = dict(year=year, training=len(prior), positives=sum(labels), reference=len(ref),
                    eligible=len(cohort), verified=len(test), observed=len(observed),
                    events=sum(label(test[i]["km"]) for i in observed), unknown=len(unknown),
                    sampled=len(sampled), sampled_eligible=sum(r["day"] in sample for r in cohort),
                    missing_events=sum(bool(label(r["km"])) for r in cohort if r["day"] not in profiles))
        results.append(fold)
        if min(Counter(labels).get(i,0) for i in (0,1)) < 5 or len(ref)<30 or len(observed)<10:
            continue
        for name in ("calendar","analysis_fit","forecast_fit"):
            train = [dict(profiles[r["day"]] if name=="forecast_fit" else r,event=y)
                     for r,y in zip(prior,labels)]
            fitted = _fit(train,ref+runs,[] if name=="calendar" else list(FIELDS))
            axis = sorted(fitted[:len(ref)])
            raw = fitted[len(ref):]
            alerts = {i for i,v in enumerate(raw) if percentile(axis,v)>=90}
            best = sorted(observed,key=lambda i:-raw[i])[:10]
            hits = sum(label(test[i]["km"]) for i in alerts.intersection(observed))
            fold[name] = dict(top10=sum(label(test[i]["km"]) for i in best), hits=hits,
                              false_alerts=len(alerts.intersection(observed))-hits,
                              unknown_alerts=len(alerts.intersection(unknown)),
                              sampled_alerts=len(alerts.intersection(sampled)))
    return results


def main(weather, flights, output):
    rows, outcomes = archive(weather,flights,"2026-12-12")
    reports = {r["day"]: dict(km=outcomes.get(r["day"],{}).get("best_triangle_km"))
               for r in rows if _complete(r) and r["day"]>="2019-09-28"}
    history = list(records(weather, reports))
    wanted = sorted(reference(history) | {r["day"] for r in history if r["km"] is not None})
    root = output/"profiles"
    root.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        profiles = {d:r for d,r in zip(wanted,pool.map(lambda d:collect(d,root),wanted)) if r}
    result = dict(missing=sorted(set(wanted)-profiles.keys()), folds=evaluate(history,profiles),
                  sensitivity=evaluate(history,profiles,"2026-12-06"))
    (output/"transfer.json").write_text(json.dumps(result,indent=2))
    for fold in result["folds"]:
        print("TRANSFER",json.dumps(fold))
    if not any("forecast_fit" in f for f in result["folds"]):
        raise ValueError("no supported folds")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
