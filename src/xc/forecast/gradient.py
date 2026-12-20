"""Explore fixed-pressure temperature and wind differences on paired GFS issues."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from math import hypot, isfinite
from pathlib import Path
import json
import sys

from xc.analysis.factors import _fit
from xc.analysis.v1 import season
from xc.forecast.global_replay import schedule
from xc.forecast.gfs import select
from xc.forecast.triangle_replay import retry

VARIABLES = {"TMP": ("t","K"), "UGRD": ("u","m s**-1"), "VGRD": ("v","m s**-1")}


def spans(index):
    lines = index.splitlines()
    targets = {}
    for line, after in zip(lines,lines[1:]):
        _, start, _, kind, level, *_ = line.split(":")
        if ((level == "850 mb" and kind == "TMP") or
                (level == "900 mb" and kind in VARIABLES)):
            key = (int(level[:3]),kind)
            if key in targets:
                raise ValueError("duplicate field")
            targets[key] = (int(start),int(after.split(":")[1])-1)
    if len(targets) != 4:
        raise ValueError("missing gradient field")
    return targets


def fetch(day, lead, base):
    import eccodes as ec
    issue, hours, cutoff, valid = schedule(day,lead)
    if not select([base],"GFS",issue,valid,cutoff) or base["unit"] != "m/s" or base["level_hpa"] != 850:
        raise ValueError("invalid baseline")
    url = (f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{issue:%Y%m%d}/00/atmos/"
           f"gfs.t00z.pgrb2.0p25.f{hours:03d}")
    if base["url"] != url:
        raise ValueError("mismatched source")
    index, stamp = retry(url+".idx")
    latest = max(stamp,datetime.fromisoformat(base["available_utc"]))
    values = {}
    for (p,kind),bounds in spans(index.decode()).items():
        data, modified = retry(url,bounds)
        latest = max(latest,modified)
        if not issue <= modified <= cutoff or latest > cutoff:
            raise ValueError("unavailable at cutoff")
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid,k)
            if (get("dataDate") != int(issue.strftime("%Y%m%d")) or get("dataTime") != 0
                    or get("validityDate") != int(valid.strftime("%Y%m%d")) or get("validityTime") != 1800
                    or get("level") != p or (get("shortName"),get("units")) != VARIABLES[kind]
                    or get("numberOfMissing")):
                raise ValueError("unexpected GRIB metadata")
            values[p,kind] = ec.codes_grib_find_nearest(gid,34.494033,-119.70265)[0]["value"]
        finally:
            ec.codes_release(gid)
    return dict(day=day, source="GFS", available_utc=latest.isoformat(),url=url,
                east=base["u"], north=base["v"],speed=hypot(base["u"],base["v"]),
                cooling=values[900,"TMP"]-values[850,"TMP"],
                change=hypot(values[900,"UGRD"]-base["u"],values[900,"VGRD"]-base["v"]))


def evaluate(rows):
    folds = []
    if len({r["day"] for r in rows}) != len(rows):
        raise ValueError("duplicate forecast")
    for year in range(2024,2028):
        train = [r for r in rows if season(r["day"])<year]
        test = sorted([r for r in rows if season(r["day"])==year], key=lambda r:r["day"])
        result = dict(year=year,days=len(test),events=sum(r["event"] for r in test))
        folds.append(result)
        if len(test)<10 or len(train)<40 or min(Counter(r["event"] for r in train).get(i,0) for i in (0,1))<5:
            continue
        wind = ["speed","east","north"]
        for name,names in (("month",[]),("wind",wind),("profile",wind+["cooling","change"])):
            p = _fit(train,test,names)
            if not all(map(isfinite,p)):
                raise ValueError("invalid prediction")
            ranked = sorted(zip(p,test),key=lambda x:-x[0])
            result[name] = dict(top10=sum(r["event"] for _,r in ranked[:10]),
                                brier=sum((v-r["event"])**2 for v,r in ranked)/len(test))
    return folds


def main(inputs, lead, flights, output):
    import secrets
    from xc.analysis.factors import REVISION
    from xc.flights.days import REGION, summarize_days
    from xc.flights.parse import parse_snapshots
    from xc.analysis.exceptional import label
    snapshots = [json.loads((flights/f"history-{y}.json").read_text()) for y in range(2016,2027)]
    parsed = parse_snapshots(snapshots,key=secrets.token_bytes(32),source_revision=REVISION)
    targets = {r["day"]:label(r["best_triangle_km"]) for r in summarize_days(parsed.flights,parsed.coverage)
               if r["site"] == REGION and r["best_triangle_km"] is not None}
    output.mkdir(exist_ok=True)
    def collect(path):
        day = path.name[4:14]
        dest = output/f"{day}.json"
        try:
            if dest.exists():
                row = json.loads(dest.read_text())
            else:
                row = fetch(day,lead,json.loads(path.read_text()))
                dest.write_text(json.dumps(row,allow_nan=False))
            return dict(row,event=targets[day])
        except (OSError,RuntimeError,ValueError) as exc:
            print("missing",day,str(exc)[:120],flush=True)
    files = sorted(inputs.glob(f"GFS-*-{lead}.json"))
    if len(files)!=196:
        raise ValueError("unexpected first-stage coverage")
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(filter(None,pool.map(collect,files)))
    report = dict(lead=lead, verified=len(rows), folds=evaluate(rows),
                  without_record=evaluate([r for r in rows if r["day"]!="2026-12-06"]))
    print("GRADIENT",json.dumps(report))
    (output/"report.json").write_text(json.dumps(report,indent=2))
    if not any("profile" in f for f in report["folds"]):
        raise ValueError("no comparable folds")


if __name__ == "__main__":
    main(Path(sys.argv[1]),int(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
