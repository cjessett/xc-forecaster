"""Three-day GFS temperature changes and moving 500 hPa minima."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import json
from math import cos, hypot, isfinite, radians
from pathlib import Path
import sys

from xc.forecast.calendar_fill import calendar
from xc.forecast.global_replay import schedule
from xc.forecast.synoptic import contrasts
from xc.forecast.triangle_replay import retry

LAGS = (0, 6, 12, 24)
SB = (34.5, -119.75)
GRID = [(i/2, j/2) for i in range(52,91) for j in range(-276,-227)]


def distance(a, b):
    return 111*hypot(a[0]-b[0], (a[1]-b[1])*cos(radians((a[0]+b[0])/2)))


def minima(grid):
    """Keep strict interior minima only. Do not assume they are cutoff lows."""
    centers = []
    for (lat,lon), z in grid.items():
        ring = [grid.get((lat+i,lon+j)) for i in (-.5,0,.5) for j in (-.5,0,.5) if i or j]
        if None not in ring and min(ring) > z:
            centers.append((lat,lon,z))
    return centers


def motion(now, previous):
    """Nearest mutual match to the closest current low within 1,500 km."""
    if not now or not previous:
        return None
    center = min(now,key=lambda c: distance(c,SB))
    prior = min(previous,key=lambda c: distance(c,center))
    if (distance(center,SB)>1500 or distance(center,prior)>600
            or min(now,key=lambda c: distance(c,prior)) != center):
        return None
    return distance(prior,SB)-distance(center,SB)


def plan(day, lag):
    if lag not in LAGS:
        raise ValueError("unsupported lag")
    issue, hours, cutoff, valid = schedule(day,3)
    url = (f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{issue:%Y%m%d}/00/atmos/"
           f"gfs.t00z.pgrb2.0p25.f{hours-lag:03d}")
    return issue, valid-timedelta(hours=lag), cutoff, url


def spans(index, lag):
    fields = {("TMP","700 mb"):"t700"}
    if lag:
        fields["TMP","500 mb"] = "t500"
    if lag in (0,6):
        fields["HGT","500 mb"] = "z"
    lines = index.splitlines()
    found = {}
    for line, after in zip(lines,lines[1:]):
        k = fields.get(tuple(line.split(":")[3:5]))
        if k:
            if k in found:
                raise ValueError("duplicate field")
            found[k] = (int(line.split(":")[1]),int(after.split(":")[1])-1)
    if len(found) != len(fields):
        raise ValueError("missing field")
    return found


def fetch(day, lag):
    import eccodes as ec
    issue, valid, cutoff, url = plan(day,lag)
    index, stamp = retry(url+".idx")
    if not issue <= stamp <= cutoff:
        raise ValueError("late index")
    result = dict(url=url)
    for key,bounds in spans(index.decode(),lag).items():
        data, modified = retry(url,bounds)
        if not issue <= modified <= cutoff:
            raise ValueError("late field")
        stamp = max(stamp,modified)
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid,k)
            expected = ("gh","gpm",500) if key=="z" else ("t","K",int(key[1:]))
            if ((get("shortName"),get("units"),get("level")) != expected
                    or get("dataDate") != int(issue.strftime("%Y%m%d")) or get("dataTime") != 0
                    or get("validityDate") != int(valid.strftime("%Y%m%d"))
                    or get("validityTime") != valid.hour*100 or get("numberOfMissing")
                    or (get("Nx"),get("Ny"),get("scanningMode")) != (1440,721,0)
                    or get("latitudeOfFirstGridPointInDegrees") != 90
                    or get("longitudeOfFirstGridPointInDegrees") != 0
                    or get("iDirectionIncrementInDegrees") != .25
                    or get("jDirectionIncrementInDegrees") != .25):
                raise ValueError("wrong GFS cycle, grid or units")
            points = GRID if key=="z" else [SB]
            idx = [int((90-lat)*4)*1440+int((lon%360)*4) for lat,lon in points]
            values = list(map(float,ec.codes_get_elements(gid,"values",idx)))
            if not all(map(isfinite,values)):
                raise ValueError("invalid grid")
            if key=="z":
                result["centers"] = minima(dict(zip(GRID,values,strict=True)))
            else:
                result[key] = values[0]
        finally:
            ec.codes_release(gid)
    return dict(result,available=stamp.isoformat())


def validate(day, lag, row):
    issue, _, cutoff, url = plan(day,lag)
    if (row["url"] != url or not issue <= datetime.fromisoformat(row["available"]) <= cutoff
            or not isfinite(row["t700"]) or (lag and not isfinite(row["t500"]))):
        raise ValueError("invalid sample")
    if lag in (0,6):
        for lat,lon,z in row["centers"]:
            if (lat,lon) not in GRID or not isfinite(z):
                raise ValueError("invalid center")


def features(day, pair, samples):
    base = contrasts("GFS",day,pair)
    for lag in LAGS:
        validate(day,lag,samples[lag])
    for lag in LAGS[1:]:
        base[f"k500_{lag}"] = samples[lag]["t500"]-pair[0]["t"][0]
        base[f"k700_{lag}"] = samples[lag]["t700"]-samples[0]["t700"]
    shift = motion(samples[0]["centers"],samples[6]["centers"])
    return dict(base, matched=int(shift is not None), approach=shift or 0.,
                weak_cooling=base["cooling_500"]/(1+base["gradient"]))


def main(inputs, output):
    known = {d for d in Path("config/profile-days.txt").read_text().splitlines() if d >= "2021-07-01"}
    days = sorted(known | set(list(calendar())[::10]))
    output.mkdir(parents=True,exist_ok=True)

    def collect(day):
        try:
            pair = json.loads((inputs/f"{day}.json").read_text())
            contrasts("GFS",day,pair)
            for lag in LAGS:
                path = output/f"{day}-{lag}.json"
                row = json.loads(path.read_text()) if path.exists() else fetch(day,lag)
                validate(day,lag,row)
                if not path.exists():
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(json.dumps(row,allow_nan=False))
                    tmp.replace(path)
            return True
        except (ValueError, OSError, RuntimeError) as exc:
            print(day,str(exc)[:120],flush=True)
            return False

    verified = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0,len(days),10):
            results = list(pool.map(collect,days[i:i+10]))
            verified += sum(results)
            print(i,sum(results),flush=True)
            if results.count(False)>=3:
                break
    if verified != len(days):
        raise ValueError("incomplete replay")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
