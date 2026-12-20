import json
from math import cos, radians

import pytest

from xc.weather.points import CONFIG, load_points


def test_corridor_and_terrain():
    points, launches = load_points()
    assert list(points) == ["santa_barbara", "montecito", "carpinteria", "rincon",
                            "casitas", "ojai", "upper_ojai", "santa_paula", "fillmore"]
    assert set(launches) == {"EJ Bowl", "Skyport", "VOR"}
    sb = points[launches["EJ Bowl"]]
    assert (sb["x"], sb["y"], sb["model_terrain_m"]) == (226, 462, 953)
    assert len({(p["x"], p["y"]) for p in points.values()}) == 9
    for p in points.values():
        assert (p["y"] // 150, p["x"] // 150) == (3, 1)
        assert 0 < cos(radians(p["ridge_bearing_deg"] - 90))


@pytest.mark.parametrize("problem", ["swapped", "duplicate", "unknown"])
def test_reject_bad_config(tmp_path, problem):
    config = json.loads(CONFIG.read_text())
    point = config["points"][1]
    if problem == "swapped":
        point["latitude"], point["longitude"] = point["longitude"], point["latitude"]
    elif problem == "duplicate":
        point["point_id"] = config["points"][0]["point_id"]
    else:
        config["launches"]["VOR"] = "unknown"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError):
        load_points(path)
