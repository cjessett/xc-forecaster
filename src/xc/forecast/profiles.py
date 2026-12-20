"""Matched forecast profiles at the Santa Barbara grid point."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from math import isfinite
from pathlib import Path
import sys

from xc.forecast.synoptic import SITES, slot
from xc.forecast.triangle_replay import retry

LEVELS = (925, 900, 850, 800, 750, 700)
FIELDS = {
    ("HGT","surface"): ("terrain","orog","m",0),
    ("TMP","2 m above ground"): ("surface","2t","K",2),
    ("DSWRF","surface"): ("solar","sdswrf","W m**-2",0),
    ("SHTFL","surface"): ("heat","ishf","W m**-2",0),
}
for p in LEVELS:
    FIELDS["TMP",f"{p} mb"] = (f"t{p}","t","K",p)
    FIELDS["HGT",f"{p} mb"] = (f"z{p}","gh","gpm",p)
    if p in (850,700):
        FIELDS["RH",f"{p} mb"] = (f"rh{p}","r","%",p)
POINTS = {}


def spans(index):
    lines = index.splitlines()
    found = {}
    for line, after in zip(lines, lines[1:]):
        spec = FIELDS.get(tuple(line.split(":")[3:5]))
        if spec:
            start, end = int(line.split(":")[1]), int(after.split(":")[1])
            if spec in found or not 0 <= start < end:
                raise ValueError("ambiguous profile index")
            found[spec] = (start,end-1)
    if len(found) != len(FIELDS):
        raise ValueError("incomplete profile index")
    return found


def fetch(source, day):
    import eccodes as ec
    issue, valid, cutoff, url = slot(source,day,False)
    index, stamp = retry(url+".idx")
    if not issue <= stamp <= cutoff:
        raise ValueError("late index")
    values = {}
    for (key,name,unit,level),bounds in spans(index.decode()).items():
        data, modified = retry(url,bounds)
        if not issue <= modified <= cutoff:
            raise ValueError("late field")
        stamp = max(stamp,modified)
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid,k)
            avg = source == "GFS" and key in ("solar","heat")
            kind = {0:"surface",2:"heightAboveGround"}.get(level,"isobaricInhPa")
            if (get("shortName").removeprefix("avg_") != name or get("units") != unit
                    or get("level") != level or get("typeOfLevel") != kind
                    or get("dataDate") != int(issue.strftime("%Y%m%d"))
                    or get("dataTime") != issue.hour*100 or get("numberOfMissing")
                    or get("validityDate") != int(valid.strftime("%Y%m%d"))
                    or get("validityTime") != valid.hour*100
                    or get("stepType") != ("avg" if avg else "instant")
                    or get("endStep")-get("startStep") != (6 if avg else 0)):
                raise ValueError(f"unexpected {key} {get('shortName')} {get('units')}")
            grid = get("md5GridSection")
            if grid not in POINTS:
                cell = ec.codes_grib_find_nearest(gid,*SITES[0])[0]
                if cell["distance"] > (3 if source == "HRRR" else 20):
                    raise ValueError("outside grid")
                POINTS[grid] = cell["index"]
            values[key] = float(ec.codes_get_elements(gid,"values",[POINTS[grid]])[0])
        finally:
            ec.codes_release(gid)
    return dict(url=url,available=stamp.isoformat(),values=values)


def features(source, day, row):
    issue, _, cutoff, url = slot(source,day,False)
    v = row["values"]
    if (source not in ("HRRR","GFS") or row["url"] != url
            or not issue <= datetime.fromisoformat(row["available"]) <= cutoff
            or set(v) != {f[0] for f in FIELDS.values()} or not all(map(isfinite,v.values()))):
        raise ValueError("invalid profile")
    surface = v["terrain"]+2
    layers = [(v[f"z{p}"],v[f"t{p}"]) for p in LEVELS]
    if any(a[0]>=b[0] for a,b in zip(layers,layers[1:])) or v["z850"] <= surface:
        raise ValueError("invalid heights")
    profile = [(surface,v["surface"])]+[(z,t) for z,t in layers if z>surface]
    rise, base = max(((t2-t1,z1-v["terrain"]) for (z1,t1),(z2,t2)
                      in zip(profile,profile[1:])), key=lambda pair:pair[0])
    return dict(inversion=max(0,rise),base_agl=base if rise>0 else 0,
                low_lapse=1000*(v["surface"]-v["t850"])/(v["z850"]-surface),
                upper_lapse=1000*(v["t850"]-v["t700"])/(v["z700"]-v["z850"]),
                rh850=v["rh850"],rh700=v["rh700"],solar=v["solar"],heat=v["heat"])


def main(inputs, output):
    for source in ("HRRR","GFS"):
        days = sorted(p.stem for p in (inputs/source).glob("*.json"))
        if len(days) != 268:
            raise ValueError("unexpected cohort")
        folder = output/source
        folder.mkdir(exist_ok=True, parents=True)

        def collect(day):
            path = folder/f"{day}.json"
            try:
                row = json.loads(path.read_text()) if path.exists() else fetch(source,day)
                features(source,day,row)
                if not path.exists():
                    path.write_text(json.dumps(row))
                return 0
            except Exception as exc:
                print(source, day, str(exc)[:150],flush=True)
                return 1

        failures = 0
        with ThreadPoolExecutor(4) as pool:
            for i in range(0,len(days),10):
                failures += sum(pool.map(collect,days[i:i+10]))
                print(source,min(i+10,len(days)),"attempted",failures,"failed",flush=True)
                if failures >= 3:
                    raise RuntimeError("profile collection interrupted")
        if failures:
            raise RuntimeError("missing profiles")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
