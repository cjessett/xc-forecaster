"""One CONUS HRRR analysis column. Use the W3 live Blosc environment."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC
from math import cos, radians, sin

from xc.schemas.v1 import WEATHER_UNITS, validate_row
from xc.weather.surface import ROOT, _download, _sample, _unpack

ALTITUDES_FT = (3000, 4000, 5000, 6500, 8000, 10000)
PRESSURES = tuple(range(950, 674, -25))
CODES = {"HGT": "geopotential_height", "TMP": "temperature",
         "UGRD": "wind_u", "VGRD": "wind_v"}


def earth_wind(u, v, longitude):
    """Rotate grid-relative HRRR components to east and north in m/s."""
    if u is None or v is None:
        return None, None
    angle = sin(radians(38.5)) * radians(longitude + 97.5)
    return u * cos(angle) + v * sin(angle), v * cos(angle) - u * sin(angle)


def pressure_rows(hour, point, terrain_m, *, fetch=_download, unpack=_unpack):
    """Return v1 rows and payload bytes. Supply same-hour W3 model terrain."""
    if hour.utcoffset() is None:
        raise ValueError("explicit offset required")
    hour = hour.astimezone(UTC)
    if hour.minute or hour.second or hour.microsecond:
        raise ValueError("whole HRRR hour required")

    def sample(job):
        p, code = job
        path = f"{p}mb/{code}"
        return _sample(f"{ROOT}/prs/{hour:%Y%m%d/%Y%m%d_%H}z_anl.zarr/{path}/{path}/",
                       point, fetch, unpack)

    jobs = [(p, code) for p in PRESSURES for code in CODES]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = dict(zip(jobs, pool.map(sample, jobs), strict=True))
    rows = []
    for p in PRESSURES:
        values = {code: results[p, code][0] for code in CODES}
        if values["TMP"] is not None:
            values["TMP"] -= 273.15
        values["UGRD"], values["VGRD"] = earth_wind(
            values["UGRD"], values["VGRD"], point["longitude"])
        for code, variable in CODES.items():
            _, quality, revision, _ = results[p, code]
            if values[code] is None and quality == "ok":
                quality = "missing_component"
            if code != "HGT" and quality == "ok":
                if terrain_m is None or values["HGT"] is None:
                    quality = "unknown_height"
                elif values["HGT"] <= terrain_m:
                    quality = "below_terrain"
            row = dict(source="hrrr_prs_anl", run_utc=None, valid_utc=hour.isoformat(),
                       point_id=point["point_id"], level_kind="pressure", level_value=p,
                       variable=variable, value=values[code] if quality == "ok" else None,
                       unit=WEATHER_UNITS[variable], available_utc=None,
                       model_terrain_m=terrain_m, quality=quality, source_revision=revision)
            validate_row("weather", row)
            rows.append(row)
    return rows, sum(sample[3] for sample in results.values())


def interpolate(rows):
    """Interpolate a single pressure column to feet MSL. Keep m/s and degC.

    Do not bridge an absent 25 hPa level. Temperature and wind can have
    different support. Unavailable targets remain explicit in the output.
    """
    levels = {}
    columns = set()
    for r in rows:
        columns.add((r["point_id"], r["valid_utc"], r["model_terrain_m"]))
        level = levels.setdefault(r["level_value"], {})
        if r["level_kind"] != "pressure" or r["variable"] in level:
            raise ValueError("expected unique pressure rows")
        level[r["variable"]] = r["value"]
    if len(columns) != 1:
        raise ValueError("expected one point and time")
    _, _, terrain = columns.pop()
    result = {}
    for ft in ALTITUDES_FT:
        z = ft * 0.3048
        target = dict(wind_u=None, wind_v=None, temperature=None, quality="unbracketed")
        result[ft] = target
        if terrain is None or z <= terrain:
            target["quality"] = "unknown_height" if terrain is None else "below_terrain"
            continue
        for p, lower in sorted(levels.items(), reverse=True):
            upper = levels.get(p - 25, {})
            a, b = lower.get("geopotential_height"), upper.get("geopotential_height")
            if a is None or a <= terrain:
                continue
            if z == a:
                upper, fraction = lower, 0
            elif b is not None and a < z < b:
                fraction = (z - a) / (b - a)
            else:
                continue
            for name in ("wind_u", "wind_v", "temperature"):
                x, y = lower.get(name), upper.get(name)
                if x is not None and y is not None:
                    target[name] = x + fraction * (y - x)
            valid = sum(target[k] is not None for k in ("wind_u", "wind_v", "temperature"))
            target["quality"] = {0: "missing", 3: "ok"}.get(valid, "partial")
            break
    return result
