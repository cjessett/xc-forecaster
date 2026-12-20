"""As-issued offshore height, cooling and pressure contrasts for Santa Barbara."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from math import hypot, isfinite
from pathlib import Path
import json
import sys

from xc.forecast.triangle_replay import cycle, retry
from xc.forecast.global_replay import schedule
from xc.forecast.calendar_fill import calendar
from xc.verification.distance_rank import read_issue

# SB, offshore center, west, east, north, south, SB east/west/north/south.
SITES = ((34.494033,-119.70265), (34.5,-122), (34.5,-124), (34.5,-120),
         (36,-122), (33,-122), (34.5,-119.2), (34.5,-120.2), (35,-119.7), (34,-119.7))
FIELDS = ("height_fall", "cooling_500", "offshore", "closure", "gradient")
INDICES = {}


def slot(source, day, early, offset=3):
    if source == "HRRR":
        issue, lead, cutoff = cycle(day)
    else:
        issue, lead, cutoff, _ = schedule(day,offset)
    lead -= 3*early
    if source == "HRRR":
        url = (f"https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{issue:%Y%m%d}/conus/"
               f"hrrr.t06z.wrfprsf{lead:02d}.grib2")
    else:
        url = (f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{issue:%Y%m%d}/00/atmos/"
               f"gfs.t00z.pgrb2.0p25.f{lead:03d}")
    return issue, issue+timedelta(hours=lead), cutoff, url


def spans(index, source, early):
    fields = {("HGT","500 mb"):"z", ("TMP","500 mb"):"t"}
    if not early:
        fields["MSLMA" if source == "HRRR" else "PRMSL","mean sea level"] = "p"
    lines = index.splitlines()
    result = {}
    for row, after in zip(lines, lines[1:]):
        key = fields.get(tuple(row.split(":")[3:5]))
        if key:
            if key in result:
                raise ValueError("duplicate field")
            result[key] = (int(row.split(":")[1]), int(after.split(":")[1])-1)
    if len(result) != len(fields):
        raise ValueError("missing field")
    return result


def fetch(source, day, early, offset=3):
    import eccodes as ec
    issue, valid, cutoff, url = slot(source, day, early, offset)
    index, stamp = retry(url+".idx")
    if not issue <= stamp <= cutoff:
        raise ValueError("late index")
    values = {}
    for key, bounds in spans(index.decode(),source,early).items():
        data, modified = retry(url,bounds)
        if not issue <= modified <= cutoff:
            raise ValueError("unavailable field")
        stamp = max(stamp,modified)
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid,k)
            names = {"z": ("gh",), "t": ("t",), "p": ("mslma",) if source=="HRRR" else ("prmsl","msl")}
            if (get("shortName") not in names[key] or get("units") != dict(z="gpm",t="K",p="Pa")[key]
                    or get("level") != (0 if key=="p" else 500) or get("numberOfMissing")
                    or get("dataDate") != int(issue.strftime("%Y%m%d")) or get("dataTime") != issue.hour*100
                    or get("validityDate") != int(valid.strftime("%Y%m%d"))
                    or get("validityTime") != valid.hour*100):
                raise ValueError("unexpected GRIB field")
            grid = get("md5GridSection")
            if grid not in INDICES:
                cells = [ec.codes_grib_find_nearest(gid,lat,lon)[0] for lat,lon in SITES]
                if max(c["distance"] for c in cells) > (3 if source=="HRRR" else 20):
                    raise ValueError("outside grid")
                INDICES[grid] = [c["index"] for c in cells]
            values[key] = list(map(float,ec.codes_get_elements(gid,"values",INDICES[grid])))
        finally:
            ec.codes_release(gid)
    return dict(url=url, available=stamp.isoformat(), **values)


def contrasts(source, day, pair, offset=3):
    for early, row in enumerate(pair):
        issue, _, cutoff, url = slot(source,day,early,offset)
        if (row["url"] != url or not issue <= datetime.fromisoformat(row["available"]) <= cutoff
                or any(len(row[k]) != len(SITES) or not all(map(isfinite,row[k]))
                       for k in ("zt" if early else "ztp"))):
            raise ValueError("invalid synoptic sample")
    now, prior = pair
    z, p = now["z"], now["p"]
    return dict(height_fall=prior["z"][0]-z[0], cooling_500=prior["t"][0]-now["t"][0],
                offshore=z[0]-z[1], closure=min(z[2:6])-z[1],
                gradient=hypot((p[6]-p[7])/92,(p[8]-p[9])/111))


def main(inputs, output):
    known = {d for d in Path("config/profile-days.txt").read_text().splitlines() if d >= "2021-07-01"}
    days = sorted(known | set(list(calendar())[::10]))
    failed = []
    for source in ("HRRR","GFS"):
        folder = output/source
        folder.mkdir(exist_ok=True, parents=True)

        def collect(day):
            try:
                read_issue(inputs/source/f"{day}.json", source)
                path = folder/f"{day}.json"
                pair = json.loads(path.read_text()) if path.exists() else [fetch(source,day,x) for x in (0,1)]
                contrasts(source,day,pair)
                if not path.exists():
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(json.dumps(pair,allow_nan=False))
                    tmp.replace(path)
                return True
            except (ValueError, RuntimeError, OSError) as exc:
                print(source,day,str(exc)[:100],flush=True)
                return False

        with ThreadPoolExecutor(max_workers=4) as pool:
            for i in range(0,len(days),10):
                count = list(pool.map(collect,days[i:i+10])).count(False)
                print(source,i,count,flush=True)
                if count:
                    failed.append((source,i,count))
                if count >= 3:
                    break
    if failed:
        raise ValueError(f"incomplete inputs {failed}")


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
