# R3-ens-coverage • Historical ECMWF ENS on Google Cloud

- [x] Repeat the [watch audit](watch.md) at the same 12 evenly spaced dates in the 268-date cohort.
- [x] Verify one perturbed member from every complete index, including timestamps and GRIB metadata.
- [x] Stop before full ensemble collection. Five earlier dates failed and the original rolling design lacks comparable training support.

The [ECMWF client GCS mirror](https://github.com/ecmwf/ecmwf-opendata/blob/main/ecmwf/opendata/urls.py) provides some historical files even after they leave the [rolling portal](https://www.ecmwf.int/en/forecasts/datasets/open-data). On December 20, 2026 the 00 UTC, 0.25° IFS ENS 90-hour checks gave these results.

| Target dates for 18 UTC | Index and sampled fields |
|---|---|
| 2021-10-21, 2022-03-11, 2022-12-06, 2023-11-03, 2024-02-08 | Index HTTP 404 |
| 2024-10-07, 2024-11-28, 2025-02-24, 2025-10-15, 2026-02-21, 2026-09-05, 2026-12-12 | All 50 perturbed members indexed for u, v and temperature at 850 hPa. Member 1 decoded for all three fields by cutoff. |

The comparison requires both the index and sampled field modification timestamps between issue and 08 Pacific on issue day. This is an archive proxy for availability. Exact GRIB cycle, level, unit, member, grid, valid time and proximity to Santa Barbara are checked. Successful probes give no assurance for remaining members, dates or leads. Do not infer forecast skill or use partial ensembles for scoring.

Reproduce with `PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.ens_coverage`. Two workers, at most 12 index and 36 field requests. Run `PYTHONPATH=src uv run --offline --locked pytest -q` for synthetic metadata tests.

A smaller deterministic comparison can reuse the original archived GFS and IFS winds and fill missing IFS day-three rows from this mirror. Restrict to dates from the first passing probe, October 7, 2024, and use the [global wind protocol](global-replay.md). At most 44 recorded dates with five events are available to train the first eligible fold. Compare on matching dates and retain the original minimum support even if a missing date renders a season ineligible.

Source © ECMWF Open Data, CC BY 4.0. Derived availability checks only.
