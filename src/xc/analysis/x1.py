"""Retrospective heating and pressure-profile diagnostics for one point."""

from calendar import isleap
from datetime import UTC, datetime, time, timedelta
from math import acos, cos, degrees, radians, sin, tan, tau

from xc.weather.surface import PACIFIC, mixing_top


def sunrise(day, point):
    """NOAA fractional-year approximation, flat horizon, UTC instant."""
    g = tau * (day.timetuple().tm_yday - 1) / (365 + isleap(day.year))
    eq = 229.18 * (0.000075 + 0.001868*cos(g) - 0.032077*sin(g)
                   - 0.014615*cos(2*g) - 0.040849*sin(2*g))
    dec = (0.006918 - 0.399912*cos(g) + 0.070257*sin(g) - 0.006758*cos(2*g)
           + 0.000907*sin(2*g) - 0.002697*cos(3*g) + 0.00148*sin(3*g))
    lat = radians(point["latitude"])
    angle = acos(cos(radians(90.833)) / (cos(lat) * cos(dec)) - tan(lat) * tan(dec))
    minutes = 720 - 4 * (point["longitude"] + degrees(angle)) - eq
    return datetime.combine(day, time(), UTC) + timedelta(minutes=minutes)


def energy_mj(samples, start, end):
    """Signed MJ/m² using exact elapsed seconds and linear hourly interpolation."""
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("offset required")
    start, end = start.astimezone(UTC), end.astimezone(UTC)
    if end <= start:
        return 0.0
    t = start.replace(minute=0, second=0, microsecond=0)
    total = 0.0
    while t < end:
        following = t + timedelta(hours=1)
        a, b = samples.get(t), samples.get(following)
        if a is None or b is None:
            return None
        left = (max(start, t) - t).total_seconds()
        right = (min(end, following) - t).total_seconds()
        mean = a + (b - a) * (left + right) / 7200
        total += mean * (right - left)
        t = following
    return total / 1e6


def heating(rows, point):
    """One W3 local day. Missing flux invalidates only that cumulative series."""
    series = {}
    dates = set()
    for row in rows:
        t = datetime.fromisoformat(row["valid_utc"])
        if t.utcoffset() is None or t.minute or t.second or t.microsecond:
            raise ValueError("expected offset-aware whole hours")
        t = t.astimezone(UTC)
        dates.add(t.astimezone(PACIFIC).date())
        samples = series.setdefault(row["variable"], {})
        if t in samples or row["point_id"] != point["point_id"]:
            raise ValueError("duplicate or mismatched point")
        samples[t] = row["value"]
    day, = dates
    start = sunrise(day, point)
    result = []
    for h in range(5, 19):
        t = datetime.combine(day, time(h), PACIFIC).astimezone(UTC)
        result.append(dict(
            valid_utc=t.isoformat(), sunrise_utc=start.isoformat(),
            solar_mj_m2=energy_mj(series.get("shortwave_radiation", {}), start, t),
            sensible_mj_m2=energy_mj(series.get("sensible_heat_flux", {}), start, t),
            top_m_msl=mixing_top(series.get("terrain", {}).get(t),
                                 series.get("boundary_layer_depth", {}).get(t))))
    return result


def stability(rows):
    """One W4 column. Lapse rate is positive for cooling with height."""
    levels = {}
    keys = set()
    for r in rows:
        keys.add((r["point_id"], r["valid_utc"], r["model_terrain_m"]))
        level = levels.setdefault(r["level_value"], {})
        if r["variable"] in level:
            raise ValueError("duplicate pressure field")
        level[r["variable"]] = r["value"]
    (_, _, ground), = keys
    column = {}
    for p, level in levels.items():
        z, temp = level.get("geopotential_height"), level.get("temperature")
        if ground is not None and z is not None and z > ground and temp is not None:
            column[p] = z, temp

    def lapse(bottom, top):
        if bottom not in column or top not in column:
            return None
        z, t = column[bottom]
        upper, temp = column[top]
        return 1000 * (t - temp) / (upper - z) if upper > z else None

    # Strongest contiguous warming layer. Never span a missing 25 hPa level.
    peak = None
    rise = 0
    pairs = 0
    for p in range(950, 675, -25):
        if lapse(p, p - 25) is None:
            rise = 0
            continue
        pairs += 1
        delta = column[p - 25][1] - column[p][1]
        rise = rise + delta if delta > 0 else 0
        peak = max(peak or 0, rise)
    return dict(lapse_925_850_c_km=lapse(925, 850), lapse_850_700_c_km=lapse(850, 700),
                inversion_c=peak, valid_pairs=pairs)


def ridge_lapse(profile):
    """Independent 4,000–5,000 ft MSL lapse rate in °C/km from W4 interpolation."""
    lower = profile.get(4000, {}).get("temperature")
    upper = profile.get(5000, {}).get("temperature")
    if lower is None or upper is None:
        return None
    return (lower - upper) / 0.3048
