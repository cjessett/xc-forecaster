# Incremental historical sample

Run after README setup. Dates are inclusive Pacific days. Defaults are the Santa Barbara anchor and a dry run. The estimate is for a cold start even when partitions exist.

```sh
export PYTHONPATH=src
uv run --offline --locked python -m xc.pipeline.backfill 2016-01-01 2026-12-19 --providers surface profile synoptic
uv run --with blosc==1.11.3 python -m xc.pipeline.backfill 2026-12-05 2026-12-07 --execute
uv run --with blosc==1.11.3 python -m xc.pipeline.backfill 2026-12-05 2026-12-06 --providers profile --profile-hours 11 --execute
uv run --with blosc==1.11.3 python -m xc.pipeline.backfill 2026-12-06 2026-12-06 --providers synoptic --execute
```

For the optional J1 join, append the following flags to the surface command after following [snapshot setup](sample.md). Supply pinned local files for each year's history plus flights.json. The revision is caller-provided provenance. Only aggregate results are saved.

```sh
--snapshots data/sample --revision 0c8c773b783cdd446e41c572e6c376b07cbb59ac
```

## Layout and recovery

- Under the ignored data/history root, use pipeline.backfill.load on source/point/YYYY-MM-DD.json.gz. Each file holds rows and gaps. Surface has 05–18 Pacific, profile includes the selected local hours in its directory name and requires surface terrain. Synoptic uses 18 UTC only. ERA5 reference rows are shared by grid cell and UTC hour under era5/. Joined summaries live under joined/.
- Repeat the command to resume. Successful partitions are reused, even when refreshing a flight join. Individual HRRR requests survive interruption under pending/ until the partition completes. The process replaces files atomically. Use one writer per partition. Inspect runs.jsonl for failed or partial dates, which cause a nonzero exit and are retried on rerun. Below-ground masks are expected. Missing data are never zeros.
- For a new model revision, changed point definitions or finalized preliminary data, select a fresh --root. Do not mix versions. The sample cache uses compressed JSON for small inspectable records. Larger analytical exports can consolidate these into Parquet.

## Cold estimate for one point

For 4,006 dates from 2016-01-01 through 2026-12-19, the default hourly profile schedule estimates 10.30 GB surface, 78.52 GB pressure and 4.41 GB ERA5 (including shared reference hours). Estimated compressed output is about 287 MB before filesystem allocation, logs, joins and temporary files. Payload assumptions come from W3–W5. This is a sizing estimate, not a charge or a coverage guarantee. Partial dates can retain substantial pending data.

A full run is separate. Before scaling, measure a wider seasonal sample, confirm missing-year policy, share HRRR tiles across points and budget runner time. Running each point independently would repeat HTTP requests. No scheduled or full-history downloads are enabled here.

The December 5–7, 2026 Santa Barbara trial saved all 168 surface records without gaps in 7,488 compressed bytes. A second run returned three cache hits. At the pinned revision, 4, 28 and 0 uploaded flights were retained respectively. December 7 was checked empty. No bad-weather label is inferred. The December 6 synoptic sample also completed with all normal years.
