# R3-cooling · Three-day GFS cooling and moving lows

Freeze the [prior comparison](synoptic.md) with the same 268 dates, 00Z issue three calendar days ahead, 08 Pacific availability cutoff, f090 valid 18Z. Reuse prior 500 hPa temperature and sea-level pressure samples. Retrieve only new fields or the expanded spatial domain from NOAA GFS. One job with four workers and a 105 minute limit, no schedule. Check for running collections before resuming. Extract issued-synoptics under inputs/synoptic and restore issued-cooling under cooling/ before running.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.cooling inputs/synoptic/GFS cooling
```

Compare the baseline distance-assisted ranking with its frozen three-hour 500 hPa cooling addition. Separately test each 6, 12 and 24 hour cooling interval (earlier minus later K at 500 and 700 hPa), the three-hour candidate plus pressure gradient and cooling divided by one plus gradient in hPa per 100 km, and the three-hour candidate plus tracked low presence and approach distance. The interaction keeps the main effects. No tuning or combinations selected after looking at these results.

Sample 500 hPa geopotential heights every 0.5 degrees within 26–45 N and 138–114 W. Locate strict minima relative to eight neighbors at f084 and f090. Match the closest current minimum within 1,500 km of Santa Barbara to its mutual nearest earlier minimum within 600 km. Positive approach is the decrease in approximate distance to Santa Barbara over six hours in km. Encode missing matches separately with zero displacement. Finite resolution, boundary exclusions and possible switches between systems limit interpretation. A tracked minimum alone cannot establish separation from the jet.

Use at least 40 earlier recorded dates with five events and five non-events before each whole season. Keep threshold and ten-per-season comparisons, known false and unknown counts, paired event-week uncertainty and sensitivity to excluding December 6. Historical folds already used for selection remain exploratory. Require the same prior support and timestamp evidence for any earlier validation.
