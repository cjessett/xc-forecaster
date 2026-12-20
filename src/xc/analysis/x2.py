"""Wind components and route constraints in m/s on an eastbound ridge axis."""

from math import cos, hypot, radians, sin


def project(u, v, bearing_deg):
    """Positive along points eastbound. Positive cross points left (inland)."""
    if u is None or v is None:
        return None, None
    a = radians(bearing_deg)
    return u * sin(a) + v * cos(a), -u * cos(a) + v * sin(a)


def shear(profile, bottom_ft=4000, top_ft=5000):
    """Magnitude of vector difference per kilometre of vertical separation."""
    if top_ft <= bottom_ft:
        raise ValueError("expected increasing altitudes")
    bottom, top = profile.get(bottom_ft, {}), profile.get(top_ft, {})
    changes = vector_change(bottom, top)
    if changes is None:
        return None
    return changes["magnitude"] / ((top_ft - bottom_ft) * 0.0003048)


def vector_change(before, after):
    """Vector change between two winds, including reversals at constant speed."""
    if any(row.get(k) is None for row in (before, after) for k in ("wind_u", "wind_v")):
        return None
    u = after["wind_u"] - before["wind_u"]
    v = after["wind_v"] - before["wind_v"]
    return dict(delta_u=u, delta_v=v, magnitude=hypot(u, v))


def daytime_change(hourly, start=9, end=15):
    """One site's fixed-altitude winds by Pacific hour on the same day."""
    if end <= start:
        raise ValueError("expected increasing hours")
    return vector_change(hourly.get(start, {}), hourly.get(end, {}))


def route_summary(points, profiles, altitude_ft=5000):
    """Use W2 point map and simultaneous W4 profiles keyed by point ID.

    Report partial maxima separately. Whole-route values require every point.
    """
    if not points:
        raise ValueError("empty corridor")
    components = {}
    missing = []
    for key, point in points.items():
        row = profiles.get(key, {}).get(altitude_ft, {})
        along, cross = project(row.get("wind_u"), row.get("wind_v"), point["ridge_bearing_deg"])
        if along is None:
            missing.append(key)
        else:
            components[key] = dict(along=along, cross=cross)
    observed = None
    if components:
        winds = [r["along"] for r in components.values()]
        observed = dict(east_headwind=max(0, -min(winds)), west_headwind=max(0, max(winds)),
                        max_crosswind=max(abs(r["cross"]) for r in components.values()))
    return dict(n_points=len(points), n_valid=len(components), missing=missing,
                coverage=len(components) / len(points), components=components,
                observed=observed, route=None if missing else observed)
