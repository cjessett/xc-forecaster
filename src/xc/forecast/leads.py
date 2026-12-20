"""Collect only missing forecast offsets for the frozen, held-out calendar."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from math import hypot, isfinite
from pathlib import Path
import sys

from xc.analysis.v1 import season
from xc.forecast.calendar_fill import calendar
from xc.forecast.synoptic import slot, SITES
from xc.forecast.triangle_replay import retry
from xc.publish.outlook import KEYS, history, timing, measure

FRESH = tuple(f"2026-12-{d}" for d in range(14,20))
OFFSETS = {"HRRR":(0,1),"GFS":tuple(range(16))}
PARAMS = {"TMP":("t","K"),"UGRD":("u","m s**-1"),"VGRD":("v","m s**-1")}
GRID = {}


def days():
    known = {r["day"] for r in history("HRRR") if season(r["day"])>=2024}
    return sorted(known | set(list(calendar())[::10]))


def spans(index, full):
    fields = {("TMP","500 mb")}
    if full:
        fields.update((k,f"{p} mb") for k in PARAMS for p in (850,900))
    lines = index.splitlines()
    result = {}
    for line,after in zip(lines,lines[1:]):
        key = tuple(line.split(":")[3:5])
        if key in fields:
            if key in result:
                raise ValueError("duplicate GFS field")
            result[key] = int(line.split(":")[1]),int(after.split(":")[1])-1
    if result.keys()!=fields:
        raise ValueError("incomplete GFS index")
    return result


def point(data, issue, valid, name, level):
    import eccodes as ec
    gid = ec.codes_new_from_message(data)
    try:
        get = lambda k: ec.codes_get(gid,k)
        if ((get("shortName"),get("units"))!=PARAMS[name] or get("typeOfLevel")!="isobaricInhPa"
                or get("level")!=int(level.split()[0]) or get("stepType")!="instant"
                or get("dataDate")!=int(issue.strftime("%Y%m%d")) or get("dataTime")!=0
                or get("validityDate")!=int(valid.strftime("%Y%m%d"))
                or get("validityTime")!=valid.hour*100 or get("numberOfMissing")
                or (get("Nx"),get("Ny"))!=(1440,721)
                or (name!="TMP" and get("uvRelativeToGrid")!=0)):
            raise ValueError("wrong GFS metadata")
        grid = get("md5GridSection")
        if grid not in GRID:
            cell = ec.codes_grib_find_nearest(gid,*SITES[0])[0]
            if cell["distance"]>20:
                raise ValueError("outside grid")
            GRID[grid] = cell["index"]
        return float(ec.codes_get_elements(gid,"values",[GRID[grid]])[0])
    finally:
        ec.codes_release(gid)


def global_row(day, offset, root):
    issue, _, cutoff, valid = timing("GFS",day,offset)
    path = root/f"gr{offset}"/f"{day}.json"
    reused = offset in (5,7) and path.exists()
    values, stamps, temps = {}, [], []
    if reused:
        row = json.loads(path.read_text())
        if (row["url"]!=slot("GFS",day,0,offset)[3] or row["day"]!=day or row["source"]!="GFS"):
            raise ValueError("wrong gradient input")
        stamps.append(datetime.fromisoformat(row["available_utc"]))
        values = {k:row[k] for k in KEYS["GFS"] if k!="cooling_500"}
    for early in (0,1):
        _, target, _, url = slot("GFS",day,early,offset)
        index, stamp = retry(url+".idx")
        stamps.append(stamp)
        fields = {}
        for key,bounds in spans(index.decode(),not early and not reused).items():
            data, modified = retry(url,bounds)
            stamps.append(modified)
            fields[key] = point(data,issue,target,*key)
        temps.append(fields["TMP","500 mb"])
        if not early and not reused:
            u,v = fields["UGRD","850 mb"],fields["VGRD","850 mb"]
            values = dict(east=u,north=v,speed=hypot(u,v),
                          cooling=fields["TMP","900 mb"]-fields["TMP","850 mb"],
                          change=hypot(fields["UGRD","900 mb"]-u,fields["VGRD","900 mb"]-v))
    if not all(issue<=s<=cutoff for s in stamps):
        raise ValueError("unavailable GFS input")
    return dict(day=day,issue=issue.isoformat(),valid=valid.isoformat(),
                available=max(stamps).isoformat(),cooling_500=temps[1]-temps[0],**values)


def validate(row,source,day,offset):
    issue,_,cutoff,valid = timing(source,day,offset)
    if (row["day"]!=day or row["issue"]!=issue.isoformat() or row["valid"]!=valid.isoformat()
            or not issue<=datetime.fromisoformat(row["available"])<=cutoff
            or not all(isfinite(row[k]) for k in KEYS[source])):
        raise ValueError("invalid forecast")


def main(root, output):
    cohort = days()
    if len(cohort)!=207 or set(cohort).intersection(FRESH):
        raise ValueError("unexpected cohort")
    for source, offsets in OFFSETS.items():
        for offset in offsets:
            folder = output/f"{source}-{offset}"
            folder.mkdir(exist_ok=True,parents=True)
            targets = list(FRESH) if (source,offset) in (("HRRR",0),("GFS",3)) else cohort+list(FRESH)

            def collect(day):
                path = folder/f"{day}.json"
                try:
                    if path.exists():
                        row = json.loads(path.read_text())
                    else:
                        row = global_row(day,offset,root) if source=="GFS" else measure(source,day,offset)
                    validate(row,source,day,offset)
                    if not path.exists():
                        path.write_text(json.dumps(row,allow_nan=False))
                    return 0
                except Exception as exc:
                    print(source,offset,day,str(exc)[:130],flush=True)
                    return 1

            failed = 0
            with ThreadPoolExecutor(6) as pool:
                for i in range(0,len(targets),12):
                    failed += sum(pool.map(collect,targets[i:i+12]))
                    if failed>=5:
                        raise RuntimeError("lead failure budget exceeded")
            print(source,offset,len(targets),failed,flush=True)


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
