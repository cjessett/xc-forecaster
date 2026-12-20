# W6 · Historical corridor archive

The one-time launch marker on main starts the public-repository Actions workflow. There is no recurring schedule. For recovery use Run workflow on main. Each standard Ubuntu runner handles one year, newest month first. Fast-forward pushes publish only weather and coverage files to weather-data. Concurrent jobs rebase their independent files. No flight or pilot inputs are read.

Scope is 2016-01-01 through 2026-12-19 inclusive, all nine W2 points, W3 surface each hour 05–18 Pacific and one W4 pressure column at 11 Pacific. ERA5 is excluded. Each point gets 56 surface and 48 pressure rows per day. Compressed data and decoding are shared within a day. The cold estimate is about 15.9 GB with up to 833,248 requests before retries. This is a payload estimate, not how much will be committed. Source gaps reduce actual transfers.

Read hrrr/YYYY/MM.json.gz with xc.pipeline.backfill.load. Index by ISO Pacific date then point_id then surface or profile. Each corresponding MM.summary.json gives expected days, complete days, file size and field counts by quality. A complete day requires every requested row at every point to be present or masked below terrain. Missing keys (404) are explicit nulls. Failed requests stop the month without publishing a checkpoint. Three failed months stop that year. Completed pairs are skipped on rerun, including months with recorded source gaps. New versions should use a separate archive path or targeted correction. Check the summaries before ranking. A finished job alone cannot prove weather coverage.

To reproduce one month locally in an ignored directory, run from the repository root.

```sh
PYTHONPATH=src uv run --locked --with blosc==1.11.3 --with urllib3==2.6.3 python -m xc.pipeline.archive 2026 12 data/hrrr
```

The Dec 6, 2026 live cross-check matched all 936 W6 field rows across nine points. The offline tests verify 404 handling, deduplication, date limits, restart and failure handling.
