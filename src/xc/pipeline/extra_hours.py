"""W4 pressure-level extension for the historical triangle-day comparison only."""

import argparse
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from urllib.error import HTTPError

from xc.pipeline.archive import downloader
from xc.pipeline.backfill import load, save
from xc.weather.points import load_points
from xc.weather.profile import interpolate, pressure_rows
from xc.weather.surface import PACIFIC, _unpack


def extra(day, locations, points, download):
    @lru_cache(maxsize=None)
    def cached(url):
        try:
            return download(url)
        except HTTPError as e:
            if e.code != 404:
                raise
            return None

    def fetch(url):
        value = cached(url)
        if value is None:
            raise HTTPError(url, 404, "missing", None, None)
        return value

    decode = lru_cache(maxsize=None)(_unpack)
    result = {}
    for key, point in points.items():
        by_hour = {}
        for r in locations[key]["surface"]:
            if r["variable"] != "terrain":
                continue
            t = datetime.fromisoformat(r["valid_utc"])
            local = t.astimezone(PACIFIC)
            if str(local.date()) != day:
                raise ValueError("wrong local day")
            if local.hour in (9, 15):
                rows, _ = pressure_rows(t, point, r["value"], fetch=fetch, unpack=decode)
                by_hour[str(local.hour)] = dict(valid_utc=r["valid_utc"],
                                               levels=interpolate(rows))
        if set(by_hour) != {"9", "15"}:
            raise ValueError("missing terrain timestamp")
        result[key] = by_hour
    return result


def collect(year, root):
    dest = root / "extra-hours" / f"{year}.json.gz"
    if dest.exists():
        return
    dates = Path("config/profile-days.txt").read_text().splitlines()
    points, _ = load_points()
    download = downloader()
    output = {}
    for month in range(1, 13):
        selected = [d for d in dates if d.startswith(f"{year}-{month:02}-")]
        if not selected:
            continue
        records = load(root / "hrrr" / str(year) / f"{month:02}.json.gz")
        for day in selected:
            output[day] = extra(day, records[day], points, download)
            print(day, flush=True)
    if not output:
        raise ValueError("no dates selected")
    save(dest, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    collect(args.year, args.root)
