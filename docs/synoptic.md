# W5 · ERA5 height at 500 hPa

Use [ARCO-ERA5](https://github.com/google-research/arco-era5) from the public Google Cloud bucket. This is retrospective analysis. Publication timestamps are unknown here, so keep these rows out of as-issued forecast replay. December 2026 data were preliminary at sampling and can change.

## Reproduce

Run at repository root after the README setup. Network reads are opt-in, with the same isolated Blosc dependency as W3.

```sh
uv run --offline --locked pytest -q tests/test_W5.py
for day in 05 06; do
  PYTHONPATH=src uv run --with blosc==1.11.3 python -m xc.weather.synoptic "2026-12-${day}T18:00:00Z" --point santa_barbara
done
```

Call synoptic(aware_datetime, point) with a point from load_points(). It returns a feature row and the contributing weather rows. Cache those rows by source, cell and UTC hour for repeated use. W6 should deduplicate baseline requests before any backfill. An ordinary cold sample uses 32 hours with two ranged reads per hour. The two adjacent dates shared one hour and took about 18.6 MB in total with deduplication.

## Definition

- Match the closest 0.25° grid cell. The Santa Barbara anchor maps to 34.50° N, 119.75° W. The full 37-level archive stores geopotential in time, level, descending latitude, east longitude order. Level index 21 is 500 hPa. Time counts hours since 1900-01-01 UTC. The reader accepts the checked float32 Blosc layout only and requests the block containing that cell.
- Divide geopotential in m²/s² by 9.80665 m/s² to obtain [geopotential height in metres](https://confluence.ecmwf.int/pages/viewpage.action?pageId=226496719). This is the height of the 500 hPa surface, not surface pressure.
- The fixed normal is the equal-weight mean for the same UTC month, day and hour in 1986–2015. This project-specific period precedes evaluation starting in 2016. It differs from Isobar's 1990–2019 reference. No smoothing. For February 29 use the midpoint of February 28 and March 1 in every reference year. Fail on missing inputs instead of silently changing the denominator.
- Anomaly = current height minus normal. Change = current height minus height exactly 24 hours earlier. Keep normal alignment in UTC and assign the output day in Pacific time. A negative change does not by itself identify a cutoff low.

## Sample results

| Date at 18 UTC (10 AM PST) | Z500 m | Normal m | Anomaly m | 24 h change m |
|---|---:|---:|---:|---:|
| Dec 5, 2026 | 5708.2 | 5723.2 | −15.0 | +64.0 |
| Dec 6, 2026 | 5656.4 | 5729.8 | −73.4 | −51.7 |

Both single-block heights matched a separate read decoding the full pressure plane at the same grid cell. Both baseline samples contained all 30 years. No gradient, low tracking or inference about flight potential is included.
