"""Frozen seasonal comparisons on matched forecast snapshots."""
import json
from pathlib import Path
import sys

from xc.analysis.knn import load
from xc.forecast.depth import features
from xc.publish.outlook import KEYS
from xc.verification.profiles import events, variants
from xc.verification.synoptic import evaluate

GROUPS = dict(depth=("depth","growth","persistence"),ridge=("along_peak","cross_mean"),
              motion=("omega",),cin=("inhibition",),wet=("soil","rain"))


def compare(rows, keys):
    methods = {"base":(keys,False),"calendar":((),False)}
    methods.update({group:(keys+fields,False) for group,fields in GROUPS.items()})
    report = evaluate(rows,keys,variants=methods)
    previous = events(rows,keys)
    for name,extras in GROUPS.items():
        current = events(rows,keys+extras)
        result = report["results"][name]
        if len(current)!=result["recall"]["n"]:
            raise ValueError("inconsistent alert counts")
        result.update(rescued=len(current-previous),lost=len(previous-current))
    return report


def inputs(source,calendar,patterns,windows,depth):
    rows = load(source,calendar,patterns,windows)
    paths = {p.stem:p for p in (depth/source).glob("*.json")}
    if len(rows)!=268 or paths.keys()!={r["day"] for r in rows}:
        raise ValueError("incomplete cohort")
    for row in rows:
        day = row["day"]
        row.update(features(source,day,json.loads(paths[day].read_text())))
    return rows


if __name__=="__main__":
    for source in KEYS:
        rows = inputs(source,*map(Path,sys.argv[1:]))
        for name,(keys,_) in variants(source).items():
            if name not in ("base","small"):
                continue
            for omit in (None,"2026-12-06"):
                data = [r for r in rows if r["day"]!=omit]
                print(json.dumps(dict(source=source,model=name,omit=omit,**compare(data,keys)),
                                 allow_nan=False),flush=True)
