# Morning replay handoff

[Actions](https://github.com/cjessett/xc-forecaster/actions/workflows/triangle-replay.yml) runs once on workflow merge or manual dispatch. Read the REPLAY lines in the job log and the morning-replay artifact (report.json and cached forecast weather). Do not duplicate a running job. Reuse the profiles cache for retries. No flight identities, raw GRIB or raw Ridgecast data are exported.

Use the pinned inputs in operations.md. Reproduce with

```sh
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.triangle_replay inputs/weather/hrrr inputs/flights replay
```

## Frozen comparison

Evaluate all 135 dates with eligible historical weather and recorded triangle results from July 2023 to December 12 2026. Use the 06 UTC HRRR cycle, lead 12 or 13 hours to 11 AM Pacific. Reject availability after 8 AM local. Fit the existing ridge screen on earlier seasons only. Score the same held-out dates using issued profiles, verifying analyses and calendar alone. The analysis comparison is diagnostic only. Preserve missing forecasts in the denominator report. No fitting to the replay.

Count hits and recorded non-exceedances at the fixed 90th percentile for each method. Sum hits over scored events for conditional recall and report total event coverage separately. Compare top ten per season for equal budgets. Repeat without December 6. Count exactly 100 km as a non-exceedance. These estimates are conditional on recorded triangles. They cannot measure how often the system would alert across all calendar days. The same seasons informed model selection in earlier analyses. Keep probabilities and alerts off the public site.

Next inspect missing reasons, report uncertainty by independent dates, check forecast versus analysis bias, then sample weather-only dates to quantify the alert burden. Never label unobserved dates as failures. Continue to longer lead models only after documenting the short-range result.
