"""Fill only missing deterministic IFS 850 hPa wind pairs on the recent cohort."""
from concurrent.futures import ThreadPoolExecutor
import json
from math import hypot, isfinite
from pathlib import Path
import sys
from urllib.error import HTTPError

from xc.forecast import gfs, ifs
from xc.forecast.ens_coverage import ROOT
from xc.forecast.global_replay import schedule
from xc.forecast.leads import days

AWS = "https://ecmwf-forecasts.s3.amazonaws.com"


def dates():
    subset = [d for d in days() if d>="2024-10-07"]
    if len(subset)!=147:
        raise ValueError("cohort changed")
    return subset


def validate(day,row):
    issue,lead,cutoff,valid = schedule(day,3)
    path = f"/{issue:%Y%m%d}/00z/ifs/0p25/oper/{issue:%Y%m%d}000000-{lead}h-oper-fc.grib2"
    if (row["url"] not in (ROOT+path,AWS+path)
            or not gfs.select([row],"IFS",issue,valid,cutoff)
            or row["unit"]!="m/s" or row["level_hpa"]!=850
            or not all(isfinite(row[k]) for k in ("u","v"))):
        raise ValueError("invalid IFS issue")
    return dict(day=day,east=row["u"],north=row["v"],speed=hypot(row["u"],row["v"]))


def fill(root,day):
    path = root/f"IFS-{day}-3.json"
    if path.exists():
        validate(day,json.loads(path.read_text()))
        return "cached"
    issue,lead,_,_ = schedule(day,3)
    try:
        row = ifs.fetch(issue.isoformat(),lead,ROOT)
        validate(day,row)
    except HTTPError as exc:
        return str(exc.code)
    except (OSError,RuntimeError,ValueError) as exc:
        return str(exc)[:100]
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(row,allow_nan=False))
    tmp.replace(path)
    return "added"


if __name__=="__main__":
    root = Path(sys.argv[1])
    targets = dates()
    if len(list(root.glob("IFS-*-3.json")))<26:
        raise ValueError("extract wind-IFS-3 first")
    with ThreadPoolExecutor(3) as pool:
        for start in range(0,len(targets),12):
            batch = targets[start:start+12]
            results = list(pool.map(lambda d:fill(root,d),batch))
            print(start,results,flush=True)
            if len(batch)==12 and not set(results)&{"cached","added"}:
                break
