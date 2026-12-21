"""Issued GEFS member winds. No inference of flight probabilities."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from math import hypot, isfinite
from pathlib import Path
from statistics import fmean
import sys

from xc.forecast.ensemble_watch import plan
from xc.forecast.gfs import ranges
from xc.forecast.leads import days
from xc.forecast.synoptic import SITES
from xc.forecast.triangle_replay import retry
from xc.publish.outlook import history

MEMBERS = range(1,31)


def span(index):
    items = list(ranges(index))
    if len(items)!=2 or [v[0] for v in items]!=["u","v"] or items[0][2]+1!=items[1][1]:
        raise ValueError("expected adjacent wind components")
    return (items[0][1],items[1][2]),items[1][1]-items[0][1]


def fetch(day,offset,member):
    import eccodes as ec
    issue,valid,cutoff,url = plan(day,offset,"geavg")
    url = url.replace("geavg",f"gep{member:02d}")
    idx, stamp = retry(url+".idx")
    if not issue<=stamp<=cutoff:
        raise ValueError("late index")
    bounds,split = span(idx.decode())
    data,modified = retry(url,bounds)
    if not issue<=modified<=cutoff:
        raise ValueError("late data")
    speeds = []
    for name,blob in (("u",data[:split]),("v",data[split:])):
        gid = ec.codes_new_from_message(blob)
        try:
            get = lambda k: ec.codes_get(gid,k)
            if (get("shortName")!=name or get("units")!="m s**-1" or get("level")!=850
                    or get("typeOfLevel")!="isobaricInhPa" or get("stepType")!="instant"
                    or get("dataDate")!=int(issue.strftime("%Y%m%d")) or get("dataTime")!=0
                    or get("validityDate")!=int(valid.strftime("%Y%m%d")) or get("validityTime")!=1800
                    or get("numberOfMissing") or get("numberOfForecastsInEnsemble")!=30
                    or get("perturbationNumber")!=member or (get("Nx"),get("Ny"))!=(720,361)):
                raise ValueError("bad member metadata")
            cell = ec.codes_grib_find_nearest(gid,*SITES[0])[0]
            if cell["distance"]>25:
                raise ValueError("wrong grid")
            speeds.append(cell["value"])
        finally:
            ec.codes_release(gid)
    return [member,max(stamp,modified).isoformat(),hypot(*speeds)]


def features(day,offset,row):
    issue,_,cutoff,url = plan(day,offset,"geavg")
    if row["template"]!=url.replace("geavg","gepNN") or [v[0] for v in row["winds"]]!=list(MEMBERS):
        raise ValueError("wrong or incomplete member set")
    speeds = []
    for _,stamp,speed in row["winds"]:
        if not issue<=datetime.fromisoformat(stamp)<=cutoff or not isfinite(speed) or speed<0:
            raise ValueError("invalid wind")
        speeds.append(speed)
    return dict(light=fmean(v<=3 for v in speeds),strong=fmean(v>=6 for v in speeds))


def main(root):
    held = set(days())
    all_dates = held|{r["day"] for r in history("GFS")}
    if len(held)!=207 or len(all_dates)!=268:
        raise ValueError("unexpected sample")
    with ThreadPoolExecutor(6) as pool:
        for offset,targets in ((3,all_dates),(2,held)):
            folder = root/str(offset)
            folder.mkdir(exist_ok=True,parents=True)
            failures = 0
            for i,day in enumerate(sorted(targets)):
                path = folder/f"{day}.json"
                if path.exists():
                    features(day,offset,json.loads(path.read_text()))
                    continue
                def obtain(member):
                    try:
                        return fetch(day,offset,member)
                    except Exception as exc:
                        return str(exc)[:100]
                winds = list(pool.map(obtain,MEMBERS))
                errors = [v for v in winds if isinstance(v,str)]
                if errors:
                    failures += 1
                    print(offset,day,len(errors),errors[0],flush=True)
                    if failures>=5:
                        raise RuntimeError("member gap limit")
                    continue
                url = plan(day,offset,"geavg")[3]
                row = dict(template=url.replace("geavg","gepNN"),winds=winds)
                features(day,offset,row)
                path.write_text(json.dumps(row,allow_nan=False))
                if i%25==0:
                    print(offset,i+1,flush=True)
            print(offset,len(targets),failures,flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
