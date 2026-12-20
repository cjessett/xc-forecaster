"""Hourly HRRR F00 surface analyses for one local day. See docs/surface.md."""

import argparse
import hashlib
import json
import math
import struct
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from time import perf_counter, sleep
from urllib.error import HTTPError, URLError
from zoneinfo import ZoneInfo

from xc.schemas.v1 import WEATHER_UNITS, validate_row
from xc.weather.coverage import ROOT, read
from xc.weather.points import load_points

PACIFIC = ZoneInfo("America/Los_Angeles")
FIELDS = {"HGT": "terrain", "HPBL": "boundary_layer_depth",
          "DSWRF": "shortwave_radiation", "SHTFL": "sensible_heat_flux"}


def mixing_top(terrain, depth):
    """Metres MSL. Never replace missing terrain or AGL depth with zero."""
    if terrain is None or depth is None or depth < 0:
        return None
    return terrain + depth


def _unpack(tile, size):
    import blosc  # optional for live reads only

    if len(tile) < 16 or not blosc.cbuffer_validate(tile):
        raise ValueError("invalid Blosc tile")
    if blosc.get_cbuffer_sizes(tile)[:2] != (size, len(tile)):
        raise ValueError("unexpected compressed tile header")
    return blosc.decompress(tile)


def _sample(base, point, fetch, unpack):
    digest = hashlib.sha256()
    total = 0

    def get(name):
        nonlocal total
        payload = fetch(base + name)
        total += len(payload)
        digest.update(payload)
        return payload

    try:
        meta = json.loads(get(".zarray"))
        if (meta["zarr_format"] != 2 or meta["order"] != "C" or meta["filters"]
                or meta["compressor"]["id"] != "blosc" or meta["dtype"] not in ("<f2", "<f4", "<f8")
                or meta["shape"] != [1059, 1799] or meta["chunks"] != [150, 150]):
            raise ValueError("unsupported HRRR metadata")
        y, row = divmod(point["y"], 150)
        x, col = divmod(point["x"], 150)
        fmt = struct.Struct({"<f2": "<e", "<f4": "<f", "<f8": "<d"}[meta["dtype"]])
        size = 150 * 150 * fmt.size
        raw = unpack(get(f"{y}.{x}"), size)
        if len(raw) != size:
            raise ValueError("unexpected decoded tile size")
        value = fmt.unpack_from(raw, (row * 150 + col) * fmt.size)[0]
        fill = meta["fill_value"]
        if fill is not None:
            fill = fmt.unpack(fmt.pack(float(fill)))[0]
        if not math.isfinite(value) or value == fill:
            return None, "fill", digest.hexdigest(), total
        return value, "ok", digest.hexdigest(), total
    except HTTPError as error:
        if error.code != 404:
            raise
        return None, "missing", None, total


def _download(url):
    """Bound retries per object, retaining a successful metadata fetch."""
    for attempt in range(3):
        try:
            return read(url)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (TimeoutError, URLError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def surface_day(day, point, *, fetch=_download, unpack=_unpack):
    """Return v1 rows and response payload bytes. Non-404 errors fail the run."""
    hours = [datetime.combine(day, time(h), PACIFIC).astimezone(UTC) for h in range(5, 19)]

    def read_field(job):
        hour, code = job
        base = f"{ROOT}/sfc/{hour:%Y%m%d/%Y%m%d_%H}z_anl.zarr/surface/{code}/surface/{code}/"
        return _sample(base, point, fetch, unpack)

    jobs = [(hour, code) for hour in hours for code in FIELDS]
    with ThreadPoolExecutor(max_workers=8) as pool:
        samples = dict(zip(jobs, pool.map(read_field, jobs), strict=True))
    rows = []
    for (hour, code), (value, quality, revision, _) in samples.items():
        variable = FIELDS[code]
        row = dict(source="hrrr_sfc_anl", run_utc=None, valid_utc=hour.isoformat(),
                   point_id=point["point_id"], level_kind="surface", level_value=None,
                   variable=variable, value=value, unit=WEATHER_UNITS[variable],
                   available_utc=None, model_terrain_m=samples[hour, "HGT"][0],
                   quality=quality, source_revision=revision)
        validate_row("weather", row)
        rows.append(row)
    return rows, sum(sample[3] for sample in samples.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day", type=date.fromisoformat)
    parser.add_argument("--point", default="santa_barbara")
    args = parser.parse_args()
    start = perf_counter()
    rows, size = surface_day(args.day, load_points()[0][args.point])
    print(f"{size} payload bytes in {perf_counter() - start:.2f}s", file=sys.stderr)
    for row in rows:
        print(json.dumps(row, allow_nan=False))
