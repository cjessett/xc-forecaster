"""Small, opt-in HRRR analysis probes. No requests on import."""

import json
from datetime import datetime
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = "https://hrrrzarr.s3.amazonaws.com"
FIELDS = {"HPBL": ("sfc", "surface"), "TMP": ("prs", "850mb")}


def read(url):
    with urlopen(url, timeout=25) as response:
        return response.read()


def probe(hour, field, fetch=read):
    """Check the Santa Barbara analysis tile. Hour is YYYYMMDDHH in UTC."""
    stamp = datetime.strptime(hour, "%Y%m%d%H")
    family, level = FIELDS[field]
    run = stamp.strftime("%Y%m%d/%Y%m%d_%Hz_anl.zarr")
    base = f"{ROOT}/{family}/{run}/{level}/{field}/{level}/{field}/"
    result = dict(hour=hour, field=field, url=base, stage="metadata")
    try:
        meta = json.loads(fetch(base + ".zarray"))
        result.update(dtype=meta["dtype"], chunks=meta["chunks"])
        if meta["chunks"] != [150, 150]:
            return dict(result, status="unexpected_grid")
        result["stage"] = "tile"
        tile = fetch(base + "3.1")
        if not tile:
            return dict(result, status="empty")
        return dict(result, status="present", tile_bytes=len(tile))
    except HTTPError as error:
        return dict(result, status="missing" if error.code == 404 else "request_failed",
                    http=error.code)
    except OSError as error:
        return dict(result, status="request_failed", error=type(error).__name__)
    except (ValueError, KeyError, TypeError):
        return dict(result, status="invalid_metadata")


if __name__ == "__main__":
    import sys
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(probe, hour, field) for hour in sys.argv[1:] for field in FIELDS]
        for job in jobs:
            print(json.dumps(job.result()), flush=True)
