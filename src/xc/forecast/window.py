"""Bounded replay of early and late forecasts from the original issue."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
from math import hypot, isfinite
from pathlib import Path
from statistics import fmean
import sys

from xc.analysis.corridor import SECTIONS
from xc.analysis.exceptional import FIELDS, label
from xc.analysis.x1 import ridge_lapse
from xc.forecast.calendar_fill import calendar
from xc.forecast.global_replay import schedule
from xc.forecast.hrrr import CODES, LEVELS, ranges
from xc.forecast.triangle_replay import cycle, retry
from xc.verification.distance_rank import GFS, outcomes, read_issue
from xc.verification.misses import replay
from xc.verification.morning import fraction, paired
from xc.weather.points import load_points
from xc.weather.profile import interpolate

POINTS = load_points()[0]
ANCHOR = "santa_barbara"
THERMAL = ("rise", "floor")
WIND = ("strengthening", "peak", "coast")
GLOBAL = {(850, "UGRD"), (850, "VGRD"), (850, "TMP"), (900, "TMP")}


def plan(source, day, late):
    if source == "HRRR":
        issue, lead, cutoff = cycle(day)
        lead += 4 if late else -2
        url = (f"https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{issue:%Y%m%d}/conus/"
               f"hrrr.t06z.wrfprsf{lead:02d}.grib2")
    elif source == "GFS":
        issue, lead, cutoff, _ = schedule(day, 3)
        lead += 6 if late else -3
        url = (f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{issue:%Y%m%d}/00/atmos/"
               f"gfs.t00z.pgrb2.0p25.f{lead:03d}")
    else:
        raise ValueError("unsupported source")
    return issue, issue+timedelta(hours=lead), cutoff, url


def global_ranges(index):
    lines = index.splitlines()
    wanted = {(code, f"{p} mb"): (p, code) for p, code in GLOBAL}
    result = {}
    for line, after in zip(lines, lines[1:]):
        key = wanted.get(tuple(line.split(":")[3:5]))
        if key:
            if key in result:
                raise ValueError("duplicate GFS field")
            result[key] = int(line.split(":")[1]), int(after.split(":")[1])-1
    if result.keys() != GLOBAL:
        raise ValueError("missing GFS fields")
    return result


def profile(name, valid, values):
    rows = [dict(point_id=name, valid_utc=valid, model_terrain_m=values[0,"HGT"],
                 level_kind="pressure", level_value=p, variable=CODES[k][2],
                 value=values[p,k] - (273.15 if k == "TMP" else 0))
            for p in LEVELS for k in CODES]
    return interpolate(rows)


def fetch(source, day, late):
    import eccodes as ec
    issue, valid, cutoff, url = plan(source, day, late)
    index, stamp = retry(url+".idx")
    if not issue <= stamp <= cutoff:
        raise ValueError("index outside availability window")
    local = source == "HRRR"
    parts = (ranges if local else global_ranges)(index.decode())
    values = {k:{} for k in POINTS}
    indices = None
    for (p, code), bounds in parts.items():
        data, modified = retry(url, bounds)
        if not issue <= modified <= cutoff:
            raise ValueError("late or invalid field")
        stamp = max(stamp, modified)
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid, k)
            expected = CODES[code][:2] if p else ("orog", "m")
            if ((get("shortName"), get("units")) != expected or get("level") != p
                    or get("dataDate") != int(issue.strftime("%Y%m%d")) or get("dataTime") != issue.hour*100
                    or get("validityDate") != int(valid.strftime("%Y%m%d"))
                    or get("validityTime") != valid.hour*100 or get("numberOfMissing")
                    or (get("Nx"),get("Ny")) != ((1799,1059) if local else (1440,721))
                    or (code in ("UGRD","VGRD") and get("uvRelativeToGrid") != int(local))):
                raise ValueError("unexpected field metadata")
            if indices is None:
                cells = [ec.codes_grib_find_nearest(gid, v["latitude"], v["longitude"])[0]
                         for v in POINTS.values()]
                if max(c["distance"] for c in cells) > (3 if local else 20):
                    raise ValueError("unexpected grid")
                indices = [c["index"] for c in cells]
            # GFS sites can share a cell. Decode each unique index once.
            unique = sorted(set(indices))
            decoded = dict(zip(unique, ec.codes_get_elements(gid, "values", unique), strict=True))
            for v, i in zip(values.values(), indices):
                v[p,code] = float(decoded[i])
        finally:
            ec.codes_release(gid)
    if local:
        columns = {k:profile(k,valid,v) for k,v in values.items()}
        stability = ridge_lapse(columns[ANCHOR])
        # A common rotation of u and v preserves speed.
        speeds = {k:hypot(c[5000]["wind_u"],c[5000]["wind_v"]) for k,c in columns.items()
                  if c[5000]["quality"] == "ok"}
    else:
        sb = values[ANCHOR]
        stability = sb[900,"TMP"]-sb[850,"TMP"]
        speeds = {k:hypot(v[850,"UGRD"],v[850,"VGRD"]) for k,v in values.items()}
    return dict(source=source, url=url, issue=issue.isoformat(), valid=valid.isoformat(),
                available=stamp.isoformat(), stability=stability, speeds=speeds)


def validate(row, source, day, late):
    issue, valid, cutoff, url = plan(source, day, late)
    if (row["source"] != source or row["url"] != url or row["issue"] != issue.isoformat()
            or row["valid"] != valid.isoformat()
            or not issue <= datetime.fromisoformat(row["available"]) <= cutoff
            or row["speeds"].keys() != POINTS.keys() or row["stability"] is None
            or not isfinite(row["stability"])
            or not all(isfinite(v) and v >= 0 for v in row["speeds"].values())):
        raise ValueError("incomplete or mismatched window")


def features(base, early, late):
    middle = base["ridge_lapse" if base["source"] == "HRRR" else "cooling"]
    a, b = early["speeds"], late["speeds"]
    return dict(rise=middle-early["stability"], floor=min(early["stability"],middle,late["stability"]),
                strengthening=fmean(b.values())-fmean(a.values()),
                peak=max(*a.values(), *b.values()), coast=fmean(b[k] for k in SECTIONS["coast"]))


def compare(rows, fields):
    results = {}
    for name, extra in (("base", ()), ("thermal", THERMAL), ("wind", WIND), ("joint", THERMAL+WIND)):
        runs = replay(rows, fields+extra)
        if not extra:
            baseline = runs
        events = [(d, r["alert"], baseline[d]["alert"]) for d,r in runs.items() if label(r["km"])]
        counts = {k:sum(r["alert"] for r in runs.values() if label(r["km"]) == v)
                  for k,v in (("false",0), ("unknown",None))}
        results[name] = dict(**counts, recall=fraction(sum(a for _,a,_ in events),len(events)),
                             gain=paired(events), tested=len(runs),
                             unlabeled=sum(r["km"] is None for r in runs.values()))
    return results


def main(calendar_root, flights, root):
    best = outcomes(flights)
    known = {d for d in Path("config/profile-days.txt").read_text().splitlines() if d >= "2021-07-01"}
    wanted = sorted(known | set(list(calendar())[::10]))
    incomplete = []
    for source, fields in (("HRRR", FIELDS), ("GFS", GFS)):
        folder = root/source
        folder.mkdir(exist_ok=True, parents=True)

        def collect(day):
            try:
                base = read_issue(calendar_root/source/f"{day}.json", source)
                pair = []
                for late in (False, True):
                    path = folder/f"{day}-{int(late)}.json"
                    row = json.loads(path.read_text()) if path.exists() else fetch(source,day,late)
                    validate(row,source,day,late)
                    if not path.exists():
                        tmp = path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(row,allow_nan=False))
                        tmp.replace(path)
                    pair.append(row)
                return dict(base, km=best[day] if day in known else None, **features(base,*pair))
            except (OSError, ValueError, RuntimeError) as exc:
                print(source,day,str(exc)[:120],flush=True)

        rows = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            for i in range(0,len(wanted),10):
                batch = list(pool.map(collect,wanted[i:i+10]))
                rows.extend(filter(None,batch))
                print(source,i,len(rows),flush=True)
                if batch.count(None) >= 3:
                    break
        missing = sorted(set(wanted)-{r["day"] for r in rows})
        report = dict(missing=missing, missing_events=sum(bool(label(best.get(d))) for d in missing),
                      full=compare(rows,fields),
                      sensitivity=compare([r for r in rows if r["day"] != "2026-12-06"],fields))
        (folder/"report.json").write_text(json.dumps(report,indent=2))
        print(source,json.dumps(report["full"]),flush=True)
        if len(missing) > 10 or not report["full"]["base"]["recall"]:
            incomplete.append(source)
    if incomplete:
        raise ValueError(f"insufficient window coverage {incomplete}")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
