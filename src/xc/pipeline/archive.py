"""One monthly HRRR corridor checkpoint. No flight data or ERA5 reads."""

import argparse
import calendar
import json
from collections import Counter
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import getproxies

from xc.pipeline.backfill import days, load, save, write
from xc.weather.points import load_points
from xc.weather.profile import pressure_rows
from xc.weather.surface import PACIFIC, _unpack, surface_day

STOP = date(2026, 12, 19)


def downloader():
    import urllib3

    retry = urllib3.Retry(total=4, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
    proxy = getproxies().get("https")
    manager = urllib3.ProxyManager(proxy) if proxy else urllib3.PoolManager()
    manager.connection_pool_kw.update(maxsize=8, block=True, retries=retry,
                               timeout=urllib3.Timeout(connect=10, read=30))

    def fetch(url):
        response = manager.request("GET", url, redirect=False)
        if response.status != 200:
            raise HTTPError(url, response.status, response.reason, response.headers, None)
        return response.data

    return fetch


def collect_day(day, points, download, unpack=_unpack):
    """Keep just one day of compressed and decoded tiles in memory."""
    @lru_cache(maxsize=None)
    def cached(url):
        try:
            return download(url)
        except HTTPError as error:
            if error.code != 404:
                raise
            return None

    def fetch(url):
        data = cached(url)
        if data is None:
            raise HTTPError(url, 404, "missing", None, None)
        return data

    decode = lru_cache(maxsize=None)(unpack)
    output = {}
    for key, point in points.items():
        surface, _ = surface_day(day, point, fetch=fetch, unpack=decode)
        terrain, = [r for r in surface if r["variable"] == "terrain"
                    and datetime.fromisoformat(r["valid_utc"]).astimezone(PACIFIC).hour == 11]
        profile, _ = pressure_rows(datetime.fromisoformat(terrain["valid_utc"]), point,
                                   terrain["value"], fetch=fetch, unpack=decode)
        output[key] = dict(surface=surface, profile=profile)
    return output


def report(records):
    counts = {"surface": Counter(), "profile": Counter()}
    complete = 0
    for locations in records.values():
        good = True
        for fields in locations.values():
            for name in counts:
                statuses = Counter(row["quality"] for row in fields[name])
                counts[name].update(statuses)
                if set(statuses) - {"ok", "below_terrain"}:
                    good = False
        complete += good
    return dict(days=len(records), complete_days=complete, fields=counts)


def checkpoint(year, month, root, *, download=None, collect=collect_day):
    first = date(year, month, 1)
    last = min(STOP, date(year, month, calendar.monthrange(year, month)[1]))
    dates = days(first, last)
    path = root / str(year) / f"{month:02}.json.gz"
    summary = path.with_suffix("").with_suffix(".summary.json")
    if path.exists() and summary.exists():
        print("cached", path)
        return
    points, _ = load_points()
    download = download or downloader()
    records = {}
    for day in dates:
        records[str(day)] = collect(day, points, download)
        print(day, flush=True)
    info = report(records)
    save(path, records)
    if load(path) != records:
        raise ValueError("checkpoint did not round-trip")
    info["bytes"] = path.stat().st_size
    write(summary, (json.dumps(info, indent=2) + "\n").encode())
    print(json.dumps(info), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("year", type=int, choices=range(2016, 2027))
    cli.add_argument("month", type=int, choices=range(1, 13))
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    checkpoint(args.year, args.month, args.root)
