"""Issued boundary layer, afternoon ridge flow and wetness on frozen dates."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
from math import isfinite
from pathlib import Path
from statistics import fmean
import sys

from xc.analysis.corridor import SECTIONS
from xc.analysis.x2 import project
from xc.forecast.synoptic import slot
from xc.forecast.triangle_replay import retry
from xc.forecast.window import ANCHOR, POINTS, plan
from xc.weather.profile import earth_wind

SITES = (ANCHOR,*SECTIONS["coast"])
GRIDS = {}
# Discipline, category, number, accepted units. GFS uses NCEP local HPBL.
CODES = {"HPBL":(0,3,18,"m"), "UGRD":(0,2,2,"m s**-1"), "VGRD":(0,2,3,"m s**-1"),
         "VVEL":(0,2,8,"Pa s**-1"), "CIN":(0,7,7,"J kg**-1"),
         "SOILW":(2,0,192,"Proportion"), "APCP":(0,1,8,"kg m**-2")}


def requests(source, day):
    issue, valid, cutoff, url = slot(source,day,False)
    local = source=="HRRR"
    soil = "0-0 m below ground" if local else "0-0.1 m below ground"
    depth = {"HPBL":"surface"}
    yield plan(source,day,False),depth
    yield (issue,valid,cutoff,url),dict(depth,VVEL="850 mb",CIN="surface",SOILW=soil)
    yield plan(source,day,True),dict(depth,UGRD="850 mb",VGRD="850 mb")
    lead = 6 if local else 84
    rain = url.split("wrfprs")[0]+"wrfsfcf06.grib2" if local else url[:-3]+"084"
    yield (issue,issue+timedelta(hours=lead),cutoff,rain),{"APCP":"surface"}


def spans(index, fields, lead):
    lines = index.splitlines()
    result = {}
    for line, after in zip(lines,lines[1:]):
        parts = line.split(":")
        name, level = parts[3:5]
        if fields.get(name)!=level:
            continue
        if name=="APCP" and parts[5]!=f"{lead-6}-{lead} hour acc fcst":
            continue
        start, stop = int(parts[1]),int(after.split(":")[1])
        if name in result or not 0<=start<stop:
            raise ValueError("ambiguous "+name)
        result[name] = (start,stop-1)
    if result.keys()!=fields.keys():
        raise ValueError(f"missing {fields.keys()-result.keys()}")
    return result


def decode(data, source, key, issue, valid):
    import eccodes as ec
    gid = ec.codes_new_from_message(data)
    local = source=="HRRR"
    try:
        get = lambda k: ec.codes_get(gid,k)
        code = tuple(get(k) for k in ("discipline","parameterCategory","parameterNumber","units"))
        expected = CODES[key]
        if not local and key=="HPBL" and code[:3]==(0,3,196) and get("centre")=="kwbc":
            expected = (0,3,196,"unknown")
        wind = key in ("UGRD","VGRD")
        level = ("isobaricInhPa",850) if wind or key=="VVEL" else (
            ("depthBelowLandLayer",0) if key=="SOILW" else ("surface",0))
        if (code!=expected or (get("typeOfLevel"),get("level"))!=level
                or (get("Nx"),get("Ny"))!=((1799,1059) if local else (1440,721))
                or get("dataDate")!=int(issue.strftime("%Y%m%d")) or get("dataTime")!=issue.hour*100
                or get("validityDate")!=int(valid.strftime("%Y%m%d")) or get("validityTime")!=valid.hour*100
                or get("stepType")!=("accum" if key=="APCP" else "instant")
                or get("endStep")-get("startStep")!=(6 if key=="APCP" else 0)
                or (wind and get("uvRelativeToGrid")!=int(local))):
            raise ValueError(f"unexpected {key} {code} {get('centre')}")
        grid = get("md5GridSection")
        if grid not in GRIDS:
            cells = [ec.codes_grib_find_nearest(gid,POINTS[k]["latitude"],POINTS[k]["longitude"])[0]
                     for k in SITES]
            if max(c["distance"] for c in cells)>(3 if local else 20):
                raise ValueError("unexpected grid")
            GRIDS[grid] = [(c["index"],(c["lon"]+180)%360-180) for c in cells]
        cells = GRIDS[grid] if wind else GRIDS[grid][:1]
        indices = sorted({i for i,_ in cells})
        values = dict(zip(indices,ec.codes_get_elements(gid,"values",indices),strict=True))
        if any(not isfinite(x) or x==get("missingValue") for x in values.values()):
            raise ValueError("missing "+key)
        return [[lon,float(values[i])] for i,lon in cells] if wind else float(values[cells[0][0]])
    finally:
        ec.codes_release(gid)


def fetch(source, timing, fields):
    issue, valid, cutoff, url = timing
    index, stamp = retry(url+".idx")
    if not issue<=stamp<=cutoff:
        raise ValueError("late index")
    values = {}
    for k,bounds in spans(index.decode(),fields,(valid-issue)//timedelta(hours=1)).items():
        data, modified = retry(url,bounds)
        if not issue<=modified<=cutoff:
            raise ValueError("late field")
        stamp = max(stamp,modified)
        values[k] = decode(data,source,k,issue,valid)
    return dict(url=url,available=stamp.isoformat(),values=values)


def features(source, day, rows):
    for row,((issue,_,cutoff,url),fields) in zip(rows,requests(source,day),strict=True):
        if (row["url"]!=url or not issue<=datetime.fromisoformat(row["available"])<=cutoff
                or row["values"].keys()!=fields.keys()):
            raise ValueError("unmatched forecast")
    early, mid, late, rain = [r["values"] for r in rows]
    along, inland = [], []
    for site,(lon,u),(x,v) in zip(SITES,late["UGRD"],late["VGRD"],strict=True):
        if x!=lon or abs(lon-POINTS[site]["longitude"])>.2:
            raise ValueError("wind grid mismatch")
        if source=="HRRR":
            u,v = earth_wind(u,v,lon)
        a,b = project(u,v,POINTS[site]["ridge_bearing_deg"])
        along.append(abs(a))
        inland.append(b)
    depths = [v["HPBL"] for v in (early,mid,late)]
    values = dict(depth=depths[1],growth=depths[1]-depths[0],persistence=depths[2]-depths[1],
                  along_peak=max(along),cross_mean=fmean(inland),omega=mid["VVEL"],
                  inhibition=abs(mid["CIN"]),soil=mid["SOILW"],rain=rain["APCP"])
    if (not all(map(isfinite,values.values())) or not all(0<=z<15000 for z in depths)
            or not 0<=values["soil"]<=1 or values["rain"]<0):
        raise ValueError("bad predictor")
    return values


def main(inputs, output):
    for source in ("HRRR","GFS"):
        days = sorted(p.stem for p in (inputs/source).glob("*.json"))
        if len(days)!=268:
            raise ValueError("unexpected cohort")
        folder = output/source
        folder.mkdir(exist_ok=True,parents=True)

        def collect(day):
            path = folder/f"{day}.json"
            try:
                rows = json.loads(path.read_text()) if path.exists() else [
                    fetch(source,*pair) for pair in requests(source,day)]
                features(source,day,rows)
                if not path.exists():
                    path.write_text(json.dumps(rows))
                return 0
            except Exception as exc:
                print(source,day,str(exc)[:150],flush=True)
                return 1

        failed = 0
        with ThreadPoolExecutor(4) as pool:
            for i in range(0,len(days),10):
                failed += sum(pool.map(collect,days[i:i+10]))
                print(source,min(i+10,len(days)),failed,flush=True)
                if failed>=3:
                    raise RuntimeError("interrupted")
        if failed:
            raise RuntimeError("missing days")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
