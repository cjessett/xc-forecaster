"""ECMWF open data IFS deterministic pressure levels."""
import json
from xc.forecast.gfs import extract, _instant


def ranges(index):
    for line in index.splitlines():
        r = json.loads(line)
        if r["levtype"] == "pl" and str(r["levelist"]) == "850" and r["param"] in ("u", "v"):
            yield r["param"], r["_offset"], r["_offset"]+r["_length"]-1


def fetch(issue, lead, root="https://ecmwf-forecasts.s3.amazonaws.com"):
    t = _instant(issue)
    prefix = (f"{root}/{t:%Y%m%d}/{t:%H}z/ifs/0p25/oper/"
              f"{t:%Y%m%d%H}0000-{lead}h-oper-fc")
    return extract("IFS", t, lead, prefix+".grib2", prefix+".index", ranges)
