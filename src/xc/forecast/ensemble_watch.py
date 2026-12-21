"""Bounded GEFS mean and spread replay plus an ECMWF ENS index coverage check."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from math import hypot, isfinite
from pathlib import Path
import sys
from urllib.error import HTTPError

from xc.forecast.gfs import read
from xc.forecast.global_replay import schedule
from xc.forecast.leads import days
from xc.forecast.synoptic import SITES
from xc.forecast.triangle_replay import retry
from xc.publish.outlook import history

FIELDS = {"UGRD":("u","m s**-1"),"VGRD":("v","m s**-1"),"TMP":("t","K")}
KINDS = {"geavg":("ens mean",0),"gespr":("ens std dev",2)}


def plan(day,offset,kind):
    if offset not in (2,3) or kind not in KINDS:
        raise ValueError("unsupported ensemble")
    issue, lead, cutoff, valid = schedule(day,offset)
    url = (f"https://noaa-gefs-pds.s3.amazonaws.com/gefs.{issue:%Y%m%d}/00/atmos/"
           f"pgrb2ap5/{kind}.t00z.pgrb2a.0p50.f{lead:03d}")
    return issue,valid,cutoff,url


def spans(index,kind):
    lines = index.splitlines()
    result = {}
    for row,after in zip(lines,lines[1:]):
        p = row.split(":")
        if p[3] in FIELDS and p[4]=="850 mb":
            if p[3] in result or p[6].strip()!=KINDS[kind][0]:
                raise ValueError("ambiguous ensemble")
            result[p[3]] = int(p[1]),int(after.split(":")[1])-1
    if result.keys()!=FIELDS.keys():
        raise ValueError("missing fields")
    return result


def fetch(day,offset,kind):
    import eccodes as ec
    issue,valid,cutoff,url = plan(day,offset,kind)
    index, stamp = retry(url+".idx")
    if not issue<=stamp<=cutoff:
        raise ValueError("late index")
    values = {}
    for key,bounds in spans(index.decode(),kind).items():
        data,modified = retry(url,bounds)
        if not issue<=modified<=cutoff:
            raise ValueError("late field")
        stamp = max(stamp,modified)
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid,k)
            if ((get("shortName"),get("units"))!=FIELDS[key] or get("level")!=850
                    or get("typeOfLevel")!="isobaricInhPa" or get("stepType")!="instant"
                    or get("dataDate")!=int(issue.strftime("%Y%m%d")) or get("dataTime")!=0
                    or get("validityDate")!=int(valid.strftime("%Y%m%d")) or get("validityTime")!=1800
                    or get("numberOfMissing") or get("numberOfForecastsInEnsemble")!=30
                    or get("derivedForecast")!=KINDS[kind][1] or (get("Nx"),get("Ny"))!=(720,361)):
                raise ValueError(f"unexpected {key} metadata")
            cell = ec.codes_grib_find_nearest(gid,*SITES[0])[0]
            if cell["distance"]>25:
                raise ValueError("outside grid")
            values[key] = float(cell["value"])
        finally:
            ec.codes_release(gid)
    return dict(url=url,available=stamp.isoformat(),values=values)


def features(day,offset,rows):
    for kind in KINDS:
        issue,_,cutoff,url = plan(day,offset,kind)
        row = rows[kind]
        v = row["values"]
        if (row["url"]!=url or not issue<=datetime.fromisoformat(row["available"])<=cutoff
                or v.keys()!=FIELDS.keys() or not all(map(isfinite,v.values()))
                or (kind=="gespr" and min(v.values())<0)):
            raise ValueError("invalid issued ensemble")
    a,b = rows["geavg"]["values"],rows["gespr"]["values"]
    return dict(mean_flow=hypot(a["UGRD"],a["VGRD"]),
                flow_spread=hypot(b["UGRD"],b["VGRD"]),temp_spread=b["TMP"])


def ens_index(day):
    issue,lead,cutoff,_ = schedule(day,3)
    url = (f"https://ecmwf-forecasts.s3.amazonaws.com/{issue:%Y%m%d}/00z/ifs/0p25/enfo/"
           f"{issue:%Y%m%d}000000-{lead}h-enfo-ef.index")
    try:
        data,stamp = read(url)
        if not issue<=stamp<=cutoff:
            return "outside cutoff"
        fields = {k:set() for k in ("u","v","t")}
        for line in data.splitlines():
            r = json.loads(line)
            if r.get("levtype")=="pl" and str(r.get("levelist"))=="850" and r.get("param") in fields:
                fields[r["param"]].add(str(r.get("number","control")))
        return "candidate" if len(set.intersection(*fields.values()))>=50 else "incomplete"
    except HTTPError as exc:
        return str(exc.code)
    except (OSError,ValueError):
        return "unreadable"


def main(output):
    held = days()
    cohort = sorted(set(held)|{r["day"] for r in history("GFS")})
    if len(held)!=207 or len(cohort)!=268:
        raise ValueError("unexpected dates")
    output.mkdir(exist_ok=True,parents=True)
    probe = output/"ens.json"
    if not probe.exists():
        sample = [cohort[i*(len(cohort)-1)//11] for i in range(12)]
        probe.write_text(json.dumps({d:ens_index(d) for d in sample}))
    print("ENS",Counter(json.loads(probe.read_text()).values()),flush=True)
    for offset,targets in ((3,cohort),(2,held)):
        folder = output/str(offset)
        folder.mkdir(exist_ok=True)

        def collect(day):
            path = folder/f"{day}.json"
            try:
                rows = json.loads(path.read_text()) if path.exists() else {
                    k:fetch(day,offset,k) for k in KINDS}
                features(day,offset,rows)
                if not path.exists():
                    path.write_text(json.dumps(rows,allow_nan=False))
                return 0
            except Exception as exc:
                print("GEFS",offset,day,str(exc)[:120],flush=True)
                return 1

        failed = 0
        with ThreadPoolExecutor(4) as pool:
            for i in range(0,len(targets),10):
                failed += sum(pool.map(collect,targets[i:i+10]))
                if failed>=3:
                    raise RuntimeError("stop on repeated failures")
        print("GEFS",offset,len(targets),failed,flush=True)
        if failed:
            raise RuntimeError("missing forecasts")


if __name__=="__main__":
    main(Path(sys.argv[1]))
