# GFS archived forecast

Use Python 3.12 and optional eccodes 2.50.1. Call xc.forecast.gfs.fetch("2026-04-01T00:00Z", 18). Read only the nearest 0.25° 850 hPa wind at Santa Barbara from the [NOAA archive](https://noaa-gfs-bdp-pds.s3.amazonaws.com/). NOAA open data, retain agency credit. No other level or coverage period verified.

The 00 UTC issue valid at 18 UTC gave east and north components 3.488 and −2.829 m/s. The later object/index Last-Modified was 03:36:43 UTC (3h37 after initialization). Use that timestamp as a conservative availability proxy, never a guaranteed latency. Reject missing cycles. The check used curl for bounded HTTP ranges and the module's ecCodes decoding. The default urllib transport was not exercised here.
