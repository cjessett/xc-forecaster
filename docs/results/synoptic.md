# R3-synoptic · Distance and offshore pressure patterns

Before replay, freeze the same 196 recorded dates plus 72 sampled unknowns as [R3-window](window.md). Target the best recorded Santa Barbara triangle in km. Use prior July–June seasons only, at least 40 training days with five events and five non-events, and evaluate seasons ending 2024–27 with the last partial. The same exploratory seasons have been used before. Compare the existing distance-assisted ranking, continuous 90th quantile fit and both variants with added synoptic fields. Use the calendar as a control. Evaluate median absolute-error loss and 90th quantile pinball loss, ten highest recorded days per season and the frozen upper training quartile. Count strictly over 100 km. Exclude unknown outcomes from training and reported errors. Repeat without December 6.

Keep HRRR 06Z valid at 11 Pacific and GFS 00Z three days earlier valid at 18Z. Sample again three hours earlier from each same issue. Require publication by 8 AM Pacific on the decision date. Reuse [calendar-profiles](calendar-fill.md) as inputs/calendar. Four workers share one bounded job. Stop each source on three failures in ten. Extract issued-synoptics into synoptic/ before resuming.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.synoptic inputs/calendar synoptic
```

The five additions are three-hour Santa Barbara 500 hPa height fall in geopotential metres and cooling in K, Santa Barbara minus offshore height, minimum cardinal neighbor minus offshore height, and magnitude of the local sea-level pressure gradient in hPa per 100 km. Offshore center is 34.5 N, 122 W. Neighbors are 2 degrees east/west and 1.5 north/south. Positive cardinal contrast indicates a sampled local depression. This cannot establish detachment from the jet or track a moving center. Neither height contrast is a climatological anomaly. The pressure gradient uses nominal 92 and 111 km spacing and nearest grid cells. Pressure reductions differ between HRRR and GFS. Keep models separate. No probability or launch recommendation.

## December 20 comparison

[Collection](https://github.com/cjessett/xc-forecaster/actions/runs/50664386310) returned both snapshots at both horizons on all 268 dates. Extract [issued-synoptics](https://github.com/cjessett/xc-forecaster/actions/runs/50664386310/artifacts/17381427063) under synoptic/ and use the [pinned flight snapshots](distance-rank.md) under inputs/flights. Replay offline without collecting again.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.verification.synoptic inputs/calendar synoptic inputs/flights
```

The first 61 dates seed training. Test on 135 recorded dates including 15 strictly over 100 km plus 72 sampled unknowns. Each model flags at or above its own prior training upper quartile. The last column instead ranks exactly ten recorded dates per season with chronological ties. This retrospective budget excludes unknowns. Baseline uses V3-distance. Continuous uses D1 with one best distance per day and cyclic month terms, without pilot information. Rank by predicted upper decile. This quantile describes daily recorded maxima, not a specific pilot.

| Model | Threshold hits / 15 | Known false | Unknown flags | Top 40 hits |
|---|---:|---:|---:|---:|
| Month continuous | 6 | 37 | 22 | 7 |
| HRRR baseline | 7 | 25 | 6 | 9 |
| HRRR continuous | 5 | 35 | 23 | 4 |
| HRRR baseline + synoptic | 7 | 30 | 6 | 8 |
| HRRR continuous + synoptic | 4 | 29 | 21 | 5 |
| GFS baseline | 6 | 28 | 17 | 8 |
| GFS continuous | 6 | 25 | 23 | 8 |
| GFS baseline + synoptic | 7 | 21 | 12 | 8 |
| GFS continuous + synoptic | 6 | 25 | 24 | 7 |

GFS with the five fields gained three exceptional days and lost two. It removed 16 known false flags and added nine. Without December 6 the gain remains 6/14 versus 5/14 with unchanged false counts. The 95% paired event-week bootstrap interval for the recall change spans −29 to +38 percentage points over 14 event weeks. Comparable HRRR change spans −21 to +18 points. These intervals condition on fixed predictions. No independent confirmation or calibration.

Mean absolute error of median distance predictions in km was 23.99 for month, 23.18 for HRRR and 23.62 for GFS. Adding synoptic fields gave 23.47 and 24.28 respectively. Upper-decile pinball loss was 6.89 for month, 7.26 and 7.41 for the weather models, and 7.29 and 7.65 with synoptic fields. Lower is better. Empirical upper-decile coverage ranged from 83% to 88%. Keep the distance estimates private.

### Exploratory follow-up

After seeing the main results we tested each additional predictor separately. For GFS, three-hour cooling at 500 hPa alone added to the baseline caught 8/15, with 26 known false and 16 unknown flags. The top 40 caught 10/15 versus 8/15, with both extra hits in the season ending June 2026. Removing December 6 gave 7/14 at threshold and 9/14 at equal budget. The paired threshold gain interval spans −20 to +43 percentage points before accounting for multiple comparisons. HRRR with cooling caught 6/15 and produced 30 known false flags. Freeze the GFS cooling candidate for independent testing.

On December 6, GFS forecast 1.07 K cooling over three hours. Median cooling was 0.71 K on exceptional days and −0.09 K on other recorded days. HRRR forecast 0.35 K warming and a weak pressure gradient of 0.34 hPa per 100 km versus medians of 1.03 and 1.52. Neither model placed a sampled depression at the fixed offshore center on any exceptional day. This sparse test cannot rule out a displaced or moving cutoff low.
