"""Read the approximate Santa Barbara to Fillmore sampling corridor."""

import json
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[3] / "config" / "points.json"


def load_points(path=CONFIG):
    """Return point records by ID and the site-to-point mapping."""
    config = json.loads(Path(path).read_text())
    points = {}
    previous_lon = -121
    for point in config["points"]:
        key = point["point_id"]
        if not key or key in points:
            raise ValueError("empty or duplicate point_id")
        if not (34 < point["latitude"] < 35 and previous_lon < point["longitude"] < -118):
            raise ValueError("expected west-to-east coordinates in Santa Barbara corridor")
        if not 0 < point["ridge_bearing_deg"] < 180:
            raise ValueError("expected eastward ridge bearing")
        if not 0 <= point["model_terrain_m"] < 3000:
            raise ValueError("unexpected model terrain")
        points[key] = point
        previous_lon = point["longitude"]
    launches = config["launches"]
    if not launches or not set(launches.values()) <= points.keys():
        raise ValueError("missing launch point")
    return points, launches
