"""Read bounded GFS GRIB ranges. Optional runtime dependency eccodes."""
from datetime import timedelta
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen
from xc.analysis.v1 import _instant


def select(runs, model, issue, valid, cutoff):
    for r in runs:
        if (r["source"] == model and _instant(r["issue_utc"]) == _instant(issue)
                and _instant(r["valid_utc"]) == _instant(valid)
                and _instant(issue) <= _instant(r["available_utc"]) <= _instant(cutoff)):
            return r
    return None


def ranges(index):
    lines = index.splitlines()
    for line, following in zip(lines, lines[1:]):
        parts = line.split(":")
        if parts[4] == "850 mb" and parts[3] in ("UGRD", "VGRD"):
            yield parts[3][0].lower(), int(parts[1]), int(following.split(":")[1])-1


def read(url, bounds=None):
    headers = {} if bounds is None else {"Range": "bytes=%d-%d" % bounds}
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        if bounds and not response.headers.get("Content-Range", "").startswith("bytes %d-%d/" % bounds):
            raise ValueError("range not honored")
        data = response.read(8_000_001)
        if len(data) > 8_000_000 or (bounds and len(data) != bounds[1]-bounds[0]+1):
            raise ValueError("invalid response size")
        return data, parsedate_to_datetime(response.headers["Last-Modified"])


def extract(model, issue, lead, url, index_url, parser):
    import eccodes as ec

    t = _instant(issue)
    valid = t + timedelta(hours=lead)
    index, available = read(index_url)
    values = {}
    for name, start, end in parser(index.decode()):
        data, stamp = read(url, (start, end))
        available = max(available, stamp)
        gid = ec.codes_new_from_message(data)
        try:
            get = lambda k: ec.codes_get(gid, k)
            if (get("shortName") != name or get("level") != 850 or get("units") != "m s**-1"
                    or get("dataDate") != int(t.strftime("%Y%m%d")) or get("dataTime") != t.hour*100
                    or get("validityDate") != int(valid.strftime("%Y%m%d"))
                    or get("validityTime") != valid.hour*100 or get("numberOfMissing")):
                raise ValueError("unexpected GRIB metadata")
            values[name] = ec.codes_grib_find_nearest(gid, 34.494033, -119.70265)[0]["value"]
        finally:
            ec.codes_release(gid)
    if set(values) != {"u", "v"}:
        raise ValueError("missing 850 hPa wind")
    return dict(source=model, issue_utc=t.isoformat(), valid_utc=valid.isoformat(),
                available_utc=available.isoformat(), url=url, level_hpa=850, unit="m/s", **values)


def fetch(issue, lead):
    t = _instant(issue)
    url = (f"https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{t:%Y%m%d}/{t:%H}/atmos/"
           f"gfs.t{t:%H}z.pgrb2.0p25.f{lead:03d}")
    return extract("GFS", t, lead, url, url+".idx", ranges)
