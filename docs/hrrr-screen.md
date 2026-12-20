# Issued HRRR profile experiment

This CLI tests whether a real forecast can feed the [strict over 100 km triangle ranking](results/exceptional.md). It does not provide an operational probability or launch advice.

Use Python 3.12, the pinned inputs in operations.md and the optional ecCodes package.

```sh
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.hrrr inputs/weather/hrrr inputs/flights 2026-12-20T06:00Z 13 2026-12-20T10:00Z
```

Arguments are the weather and Ridgecast roots, forecast initialization UTC, lead hours and decision cutoff. Require 11 AM Pacific valid time. Use the exact [NOAA HRRR CONUS pressure forecast](https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20261220/conus/hrrr.t06z.wrfprsf13.grib2). The later object/index modification time is a conservative availability proxy. Never substitute a newer cycle or analysis. The command reads 21 bounded GRIB messages, including terrain and five pressure levels from 925 through 825 hPa. Rotate grid winds before W4 interpolation. The historical reference starts with the first published dashboard day and excludes the target season.

## Integration check

The December 20 06Z cycle was available by 07:16:51 UTC, before the 10Z cutoff. For 19Z, the decoded ridge profile gave 7.74 m/s at 5,000 ft, 8.74 m/s/km vector shear and −0.54 °C/km lapse over 4,000–5,000 ft. The exploratory ranking was around the 44th percentile. This is a relative score. It says nothing about calibration. The check used cached HTTP byte ranges with original headers. The default reader was separately checked against the index and a height range.

Next collect exact issued cycles across multiple seasons and compare fixed alert thresholds with known triangle outcomes. Measure missing forecasts separately and retain every issued rank. Do not tune on the December 6 record. GFS and IFS require separate handling because their vertical sampling differs. Never silently fill 25 hPa gaps.
