# R3-cooling · Three-day GFS cooling and moving lows

Freeze the [prior comparison](synoptic.md) with the same 268 dates, 00Z issue three calendar days ahead, 08 Pacific availability cutoff, f090 valid 18Z. Reuse prior 500 hPa temperature and sea-level pressure samples. Retrieve only new fields or the expanded spatial domain from NOAA GFS. One job with four workers and a 105 minute limit, no schedule. Check for running collections before resuming. Extract issued-synoptics under inputs/synoptic and restore issued-cooling under cooling/ before running.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.cooling inputs/synoptic/GFS cooling
```

Compare the baseline distance-assisted ranking with its frozen three-hour 500 hPa cooling addition. Separately test each 6, 12 and 24 hour cooling interval (earlier minus later K at 500 and 700 hPa), the three-hour candidate plus pressure gradient and cooling divided by one plus gradient in hPa per 100 km, and the three-hour candidate plus tracked low presence and approach distance. The interaction keeps the main effects. No tuning or combinations selected after looking at these results.

Sample 500 hPa geopotential heights every 0.5 degrees within 26–45 N and 138–114 W. Locate strict minima relative to eight neighbors at f084 and f090. Match the closest current minimum within 1,500 km of Santa Barbara to its mutual nearest earlier minimum within 600 km. Positive approach is the decrease in approximate distance to Santa Barbara over six hours in km. Encode missing matches separately with zero displacement. Finite resolution, boundary exclusions and possible switches between systems limit interpretation. A tracked minimum alone cannot establish separation from the jet.

Use at least 40 earlier recorded dates with five events and five non-events before each whole season. Keep threshold and ten-per-season comparisons, known false and unknown counts, paired event-week uncertainty and sensitivity to excluding December 6. Historical folds already used for selection remain exploratory. Require the same prior support and timestamp evidence for any earlier validation.

## December 20 results

[Collection](https://github.com/cjessett/xc-forecaster/actions/runs/50665763240) produced 1,072 validated files for 268 dates. Extract [issued-cooling](https://github.com/cjessett/xc-forecaster/actions/runs/50665763240/artifacts/17382540461) to cooling/ alongside the [synoptic](synoptic.md) and [calendar](calendar-fill.md) inputs and the pinned Ridgecast metadata from [V3-distance](distance-rank.md). No new collection is needed for this comparison.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.verification.cooling inputs/calendar inputs/synoptic cooling inputs/flights
```

Use the prior-season distance-assisted target for every row, including cyclic month only. This differs from the binary and continuous calendar controls in other reports. There are 61 initial training days, 135 later recorded dates including 15 strictly over 100 km, and 72 sampled unknowns. Thresholds use each fit's own earlier upper quartile. The last column counts hits among the top ten recorded dates in each of four seasons retrospectively. Unknowns cannot count as failures or enter the top ten.

| Added fields | Threshold hits / 15 | Known false | Unknown alerts | Top 40 hits |
|---|---:|---:|---:|---:|
| Month only, no weather | 5 | 36 | 13 | 7 |
| GFS baseline | 6 | 28 | 17 | 8 |
| 500 hPa 3 h cooling | 8 | 26 | 16 | 10 |
| 3 h plus gradient and interaction | 7 | 22 | 14 | 9 |
| 3 h plus tracked motion | 8 | 29 | 14 | 9 |
| 500 hPa 6 h | 6 | 24 | 17 | 8 |
| 500 hPa 12 h | 6 | 31 | 20 | 7 |
| 500 hPa 24 h | 6 | 29 | 18 | 7 |
| 700 hPa 6 h | 6 | 29 | 17 | 6 |
| 700 hPa 12 h | 6 | 29 | 19 | 5 |
| 700 hPa 24 h | 6 | 30 | 19 | 7 |

Removing December 6 reduces every hit count by one, with unchanged false and unknown counts. The 3 h threshold recall of 8/15 has a Wilson 95% interval of 30–75%. Paired event-week bootstrap intervals for recall gain versus baseline span −20 to +43 percentage points for 3 h and −14 to +27 for the interaction. Fourteen event weeks, repeated model selection and fixed fits limit inference. Both extra 3 h top-ten hits came from the season ending June 2026.

In the December 3 issue for December 6, the matched 500 hPa minimum moved from 40.5 N 127.5 W to 37.5 N 125 W between 12Z and 18Z. Approximate distance fell from 954 to 577 km. GFS forecast 1.07 K cooling at 500 hPa over three hours and 2.51 K over six. Track matches were available on 6/15 exceptional and 44/120 other recorded days. Approaching matches occurred on 3/15 and 23/120 respectively. These are forecast snapshots, not observed storm tracks.

### Earlier-season availability

Checked both f087 and f090 index Last-Modified headers for all 76 earlier Ridgecast triangle dates. Use the NOAA GFS archive path gfs.YYYYMMDD/00/ for issues before March 23, 2021 and the atmos/ subdirectory thereafter. For 65 dates both returned 404, eight pairs failed the issue-to-cutoff timestamp check, and only March 6, 17 and 28 of 2021 passed both index checks. No claim of verified GRIB availability follows from the indexes. Even adding all three to the 29 earlier training dates for the season ending 2023 falls short of 40. No additional season qualified. Keep the three-hour candidate frozen for future independent validation. No probabilities or live ranking changes.
