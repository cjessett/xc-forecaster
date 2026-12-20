"""Experimental issued HRRR profile screen. Never infer a calibrated probability."""
import argparse
from datetime import timedelta
import json
from pathlib import Path

from xc.analysis.exceptional import features, records, score
from xc.analysis.n1 import archive
from xc.analysis.v1 import PACIFIC, _instant
from xc.analysis.x3 import _complete
from xc.forecast.gfs import read
from xc.weather.points import load_points
from xc.weather.profile import earth_wind, interpolate

CODES = {"TMP": ("t", "K", "temperature"), "HGT": ("gh", "gpm", "geopotential_height"),
         "UGRD": ("u", "m s**-1", "wind_u"), "VGRD": ("v", "m s**-1", "wind_v")}
LEVELS = (825, 850, 875, 900, 925)


def ranges(index):
    lines = index.splitlines()
    found = {}
    for line, after in zip(lines, lines[1:]):
        fields = line.split(":")
        code, level = fields[3:5]
        if code == "HGT" and level == "surface":
            key = (0, code)
        elif code in CODES and level in {f"{p} mb" for p in LEVELS}:
            key = (int(level.split()[0]), code)
        else:
            continue
        if key in found:
            raise ValueError("duplicate field")
        found[key] = (int(fields[1]), int(after.split(":")[1])-1)
    if len(found) != len(LEVELS)*len(CODES)+1:
        raise ValueError("incomplete HRRR index")
    return found


def fetch(issue, lead, cutoff, reader=read):
    t, cutoff = _instant(issue), _instant(cutoff)
    valid = t + timedelta(hours=lead)
    local = valid.astimezone(PACIFIC)
    if local.hour != 11 or t.minute or t.second or t.microsecond or not t <= cutoff < valid:
        raise ValueError("require 11 Pacific and a prior decision cutoff")
    url = (f"https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.{t:%Y%m%d}/conus/"
           f"hrrr.t{t:%H}z.wrfprsf{lead:02d}.grib2")
    index, available = reader(url+".idx")
    if available > cutoff:
        raise ValueError("index unavailable at cutoff")
    parts = ranges(index.decode())
    import eccodes as ec
    point = load_points()[0]["santa_barbara"]
    values = {}
    location = None
    for (level, code), bounds in parts.items():
        data, stamp = reader(url, bounds)
        available = max(stamp, available)
        if not t <= stamp <= cutoff:
            raise ValueError("cycle unavailable at cutoff")
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid, k)
            short, unit = CODES[code][:2] if level else ("orog", "m")
            if (get("shortName") != short or get("units") != unit or get("level") != level
                    or get("dataDate") != int(t.strftime("%Y%m%d")) or get("dataTime") != t.hour*100
                    or get("validityDate") != int(valid.strftime("%Y%m%d"))
                    or get("validityTime") != valid.hour*100
                    or (short in ("u", "v") and get("uvRelativeToGrid") != 1)):
                raise ValueError("wrong HRRR field or cycle")
            if location is None:
                location = ec.codes_grib_find_nearest(gid, point["latitude"], point["longitude"])[0]
                if location["distance"] > 3:
                    raise ValueError("unexpected grid")
            if get("Nx") != 1799 or get("Ny") != 1059 or get("numberOfMissing"):
                raise ValueError("inconsistent or incomplete CONUS grid")
            values[level, code] = ec.codes_get_elements(gid, "values", [location["index"]])[0]
        finally:
            ec.codes_release(gid)
    rows = []
    for p in LEVELS:
        u, v = earth_wind(values[p,"UGRD"], values[p,"VGRD"], location["lon"]-360)
        for name, value in (("wind_u",u), ("wind_v",v), ("temperature",values[p,"TMP"]-273.15),
                            ("geopotential_height",values[p,"HGT"])):
            rows.append(dict(point_id=point["point_id"], valid_utc=valid.isoformat(),
                             model_terrain_m=values[0,"HGT"], variable=name, value=value,
                             level_kind="pressure", level_value=p))
    fields = features(interpolate(rows), point["ridge_bearing_deg"])
    if not fields:
        raise ValueError("unbracketed ridge profile")
    return dict(day=str(local.date()), issue_utc=t.isoformat(), valid_utc=valid.isoformat(),
                cutoff_utc=cutoff.isoformat(), available_utc=available.isoformat(),
                source="HRRR", url=url, **fields)


def screen(history, run):
    result = score(history, [run])
    return dict(run=run, experimental_rank=result[0] if result else None, probability=None)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("weather", type=Path)
    cli.add_argument("flights", type=Path)
    cli.add_argument("issue")
    cli.add_argument("lead", type=int)
    cli.add_argument("cutoff")
    args = cli.parse_args()
    run = fetch(args.issue, args.lead, args.cutoff)
    weather, outcomes = archive(args.weather, args.flights, "2026-12-12")
    reports = {r["day"]: dict(km=outcomes.get(r["day"], {}).get("best_triangle_km"))
               for r in weather if _complete(r) and r["day"] >= "2019-09-28"}
    print(json.dumps(screen(list(records(args.weather, reports)), run), indent=2))
