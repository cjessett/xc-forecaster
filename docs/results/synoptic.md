# R3-synoptic · Distance and offshore pressure patterns

Before replay, freeze the same 196 recorded dates plus 72 sampled unknowns as [R3-window](window.md). Target the best recorded Santa Barbara triangle in km. Use prior July–June seasons only, at least 40 training days with five events and five non-events, and evaluate seasons ending 2024–27 with the last partial. The same exploratory seasons have been used before. Compare the existing distance-assisted ranking, continuous 90th quantile fit and both variants with added synoptic fields. Use the calendar as a control. Evaluate median absolute-error loss and 90th quantile pinball loss, ten highest recorded days per season and the frozen upper training quartile. Count strictly over 100 km. Exclude unknown outcomes from training and reported errors. Repeat without December 6.

Keep HRRR 06Z valid at 11 Pacific and GFS 00Z three days earlier valid at 18Z. Sample again three hours earlier from each same issue. Require publication by 8 AM Pacific on the decision date. Reuse [calendar-profiles](calendar-fill.md) as inputs/calendar. Four workers share one bounded job. Stop each source on three failures in ten. Extract issued-synoptics into synoptic/ before resuming.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.synoptic inputs/calendar synoptic
```

The five additions are three-hour Santa Barbara 500 hPa height fall in geopotential metres and cooling in K, Santa Barbara minus offshore height, minimum cardinal neighbor minus offshore height, and magnitude of the local sea-level pressure gradient in hPa per 100 km. Offshore center is 34.5 N, 122 W. Neighbors are 2 degrees east/west and 1.5 north/south. Positive cardinal contrast indicates a sampled local depression. This cannot establish detachment from the jet or track a moving center. Neither height contrast is a climatological anomaly. The pressure gradient uses nominal 92 and 111 km spacing and nearest grid cells. Pressure reductions differ between HRRR and GFS. Keep models separate. No probability or launch recommendation.
