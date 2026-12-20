from urllib.error import HTTPError

from xc.pipeline.extra_hours import extra


def test_two_local_times_across_dst_and_no_zero_fill():
    for day, hours in [("2026-12-06", [17, 23]), ("2026-07-01", [16, 22])]:
        urls = []

        def missing(url):
            urls.append(url)
            raise HTTPError(url, 404, "missing", None, None)

        points = {p: dict(point_id=p, x=226, y=462, longitude=-119.7) for p in ("a", "b")}
        terrain = [dict(variable="terrain", valid_utc=f"{day}T{h}:00Z", value=950) for h in hours]
        result = extra(day, {p: dict(surface=terrain) for p in points}, points, missing)
        assert len(set(urls)) == len(urls) == 96
        assert result["a"]["9"]["levels"][5000]["wind_u"] is None
        assert result["b"]["15"]["valid_utc"] == terrain[1]["valid_utc"]
