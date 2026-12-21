"""Evaluate fixed rank 90 and first recorded 20 km launch on issued forecasts."""
import json
from pathlib import Path
from statistics import fmean
import sys

from xc.analysis.v1 import season
from xc.forecast.leads import OFFSETS
from xc.publish.guidance import archive, design, models, samples
from xc.publish.outlook import history
from xc.verification.agreement import inputs


def summary(rows):
    if not rows:
        return None
    return dict(days=len(rows),mae=round(fmean(r[0] for r in rows),2),
                baseline=round(fmean(r[1] for r in rows),2),
                covered=round(fmean(r[2] for r in rows),3))


def main(root,*paths):
    flights = archive(root)
    _,forecasts = inputs(*paths)
    for source,offsets in OFFSETS.items():
        totals = {i:[[],[]] for i in offsets}
        for year in range(2024,2028):
            groups = samples(history(source),flights,year)
            forecast = models(source,year,flights)
            baseline = models(source,year,flights,True)
            for j,group in enumerate(groups):
                days = {}
                for r in group:
                    if season(r["day"])==year and (j or r["ability_rank"]>=90):
                        days.setdefault(r["day"],[]).append(r["km"])
                for i in offsets:
                    for day,ys in days.items():
                        x = design(forecasts[source,i][day])
                        lo,mid,hi = forecast[j](x)
                        base = baseline[j](x)[1]
                        totals[i][j].append((fmean(abs(v-mid) for v in ys),
                                             fmean(abs(v-base) for v in ys),
                                             fmean(lo<=v<=hi for v in ys)))
        for i,(d,t) in totals.items():
            print(json.dumps(dict(source=source,lead=i,distance=summary(d),launch=summary(t))))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
