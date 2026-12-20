"""ERA5 Z500 at the nearest quarter-degree cell. See docs/synoptic.md."""

import argparse
import hashlib
import json
import math
import struct
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from statistics import fmean
from time import sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from xc.schemas.v1 import validate_row
from xc.weather.points import load_points

ROOT = ("https://storage.googleapis.com/storage/v1/b/gcp-public-data-arco-era5/o/"
        "ar%2Ffull_37-1h-0p25deg-chunk-1.zarr-v3%2Fgeopotential%2F")
EPOCH = datetime(1900, 1, 1, tzinfo=UTC)
YEARS = range(1986, 2016)
G0 = 9.80665
SIZE = 37 * 721 * 1440 * 4
HEADER = 2048


def utc_hour(t):
    if t.utcoffset() is None:
        raise ValueError("explicit UTC offset required")
    t = t.astimezone(UTC)
    if t.minute or t.second or t.microsecond:
        raise ValueError("whole UTC hour required")
    return t


def normal_hours(t):
    """Match UTC month, day and hour. Give each year the same weight."""
    t = utc_hour(t)
    if t.year <= YEARS[-1]:
        raise ValueError("normal overlaps evaluation period")
    if (t.month, t.day) == (2, 29):
        return [(t.replace(year=y, day=28), t.replace(year=y, month=3, day=1))
                for y in YEARS]
    return [(t.replace(year=y),) for y in YEARS]


def _range(index, start, stop):
    """Require exact partial content. Never download a global hour as fallback."""
    req = Request(f"{ROOT}{index}.0.0.0?alt=media",
                  headers={"Range": f"bytes={start}-{stop - 1}"})
    for attempt in range(3):
        try:
            with urlopen(req, timeout=30) as response:
                prefix = f"bytes {start}-{stop - 1}/"
                if response.status != 206 or not response.headers.get("Content-Range", "").startswith(prefix):
                    raise ValueError("unexpected ERA5 byte range")
                data = response.read(stop - start + 1)
                if len(data) != stop - start:
                    raise ValueError("incomplete ERA5 block")
                return data
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (TimeoutError, URLError):
            if attempt == 2:
                raise
        sleep(2 ** attempt)


def _block(header, offset):
    """Locate a single full Blosc block in the pinned ARCO layout."""
    if len(header) != HEADER or header[:4] != bytes((2, 1, 33, 4)):
        raise ValueError("unsupported ERA5 encoding")
    size, width, total = struct.unpack_from("<III", header, 4)
    if size != SIZE or width != 524288 or not 0 <= offset < size:
        raise ValueError("unexpected ERA5 layout")
    count = math.ceil(size / width)
    offsets = struct.unpack_from(f"<{count}I", header, 16)
    if len(set(offsets)) != count or min(offsets) < 16 + 4 * count or max(offsets) >= total:
        raise ValueError("invalid ERA5 offsets")
    start = offsets[offset // width]
    stop = min(pos for pos in (*offsets, total) if pos > start)
    if stop - start > width + 64:
        raise ValueError("oversized ERA5 block")
    return start, stop, width


def _decode(frame):
    import blosc

    if not blosc.cbuffer_validate(frame):
        raise ValueError("invalid ERA5 frame")
    return blosc.decompress(frame)


def grid(point):
    y = round((90 - point["latitude"]) * 4)
    x = round(point["longitude"] * 4) % 1440
    if not 0 <= y <= 720:
        raise ValueError("invalid latitude")
    return y, x


def height_row(t, point, *, fetch=_range, decode=_decode):
    """Read Z500 and return a historical v1 weather record."""
    t = utc_hour(t)
    index = (t - EPOCH) // timedelta(hours=1)
    y, x = grid(point)
    offset = ((21 * 721 + y) * 1440 + x) * 4
    header = fetch(index, 0, HEADER)
    start, stop, width = _block(header, offset)
    payload = fetch(index, start, stop)
    if len(payload) != stop - start:
        raise ValueError("short ERA5 payload")
    # Rebase this independent compressed block into a one-block Blosc frame.
    frame = header[:4] + struct.pack("<IIII", width, width, 20 + len(payload), 20) + payload
    raw = decode(frame)
    if len(raw) != width:
        raise ValueError("wrong decoded length")
    z = struct.unpack_from("<f", raw, offset % width)[0]
    if not math.isfinite(z):
        raise ValueError(f"missing ERA5 value at {t.isoformat()}")
    row = dict(source="arco_era5", run_utc=None, valid_utc=t.isoformat(),
               point_id=point["point_id"], level_kind="pressure", level_value=500,
               variable="geopotential_height", value=z / G0, unit="m", available_utc=None,
               model_terrain_m=None, quality="reanalysis_or_preliminary",
               source_revision=hashlib.sha256(header + payload).hexdigest())
    validate_row("weather", row)
    return row


def synoptic(t, point, *, reader=height_row):
    """Return features plus the contributing weather rows for reuse and audit."""
    t = utc_hour(t)
    groups = normal_hours(t)
    prior = t - timedelta(days=1)
    hours = list(dict.fromkeys([t, prior, *(h for group in groups for h in group)]))
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = dict(zip(hours, pool.map(lambda h: reader(h, point), hours), strict=True))
    for h, row in rows.items():
        if (row["point_id"] != point["point_id"] or datetime.fromisoformat(row["valid_utc"]) != h
                or row["unit"] != "m" or row["level_value"] != 500
                or row["variable"] != "geopotential_height" or not math.isfinite(row["value"])):
            raise ValueError("inconsistent Z500 input")
    normal = fmean(fmean(rows[h]["value"] for h in group) for group in groups)
    height = rows[t]["value"]
    y, x = grid(point)
    features = dict(day=t.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat(),
                    point_id=point["point_id"], source="arco_era5", run_utc=None,
                    valid_utc=t.isoformat(), feature_version="z500-1986-2015-v1",
                    latitude=90 - y / 4, longitude=(x / 4 + 180) % 360 - 180,
                    z500_m=height, normal_m=normal, normal_years=len(groups),
                    anomaly_m=height - normal, change_24h_m=height - rows[prior]["value"])
    validate_row("features", features)
    return features, list(rows.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hour", type=datetime.fromisoformat)
    parser.add_argument("--point", default="santa_barbara")
    args = parser.parse_args()
    features, _ = synoptic(args.hour, load_points()[0][args.point])
    print(json.dumps(features, allow_nan=False))
