# HRRR archive and first retrospective comparison

[Weather snapshot](https://github.com/cjessett/xc-forecaster/tree/9f474594ad6907cf931d6a5f6c3bc569feb60ea4/hrrr) · [Collection run](https://github.com/cjessett/xc-forecaster/actions/runs/50588807907) · [Reader and layout](archive.md)

All 11 jobs succeeded. All 132 monthly compressed files matched their GitHub blob IDs and coverage summaries. The 145,831,557 bytes are stored payloads, excluding Git and summaries. Source transfer was estimated at 15.9 GB before collection, not metered. The archive covers January 1, 2016 through December 19, 2026. Nine locations share 14 hourly surface samples and one 11 AM Pacific pressure column each day. No ERA5 or pilot data is stored here.

## Coverage

| Year | Dates | Complete raw inputs | 5,000 ft wind at all points | Santa Barbara X3 |
|---|---:|---:|---:|---:|
| 2016 | 366 | 0 | 0 | 0 |
| 2017 | 365 | 0 | 0 | 0 |
| 2018 | 365 | 115 | 89 | 15 |
| 2019 | 365 | 264 | 234 | 36 |
| 2020 | 366 | 257 | 228 | 53 |
| 2021 | 365 | 268 | 365 | 365 |
| 2022 | 365 | 261 | 360 | 355 |
| 2023 | 365 | 265 | 355 | 355 |
| 2024 | 366 | 324 | 366 | 366 |
| 2025 | 365 | 363 | 363 | 363 |
| 2026 | 353 | 351 | 353 | 351 |
| Total | 4006 | 2468 | 2713 | 2259 |

These columns measure different requirements. Full raw coverage allows physical below-ground masks but requires every requested source field. Missing evening radiation can prevent full coverage without affecting X3. Conversely, complete pressure levels may not bracket a fixed altitude above terrain.

The first sampled pressure data appeared July 12, 2018. In total 940 dates lack usable pressure records at every point. On 796 dates shear alone prevented Santa Barbara ranking. No date had all four X3 inputs at every point. Keep X3 site-specific. Do not require a complete nine-point score or treat a missing 4,000 ft wind as calm. Evaluate sensitivity to the coverage change starting in 2021 before selecting predictors.

## December 6 and the X3 baseline

The Santa Barbara [equal-weight index](results/X3.md) ranked December 6, 2026 at the 90.3rd percentile against 196 eligible earlier December dates and at the 71.8th percentile against 2,089 eligible prior-season dates overall. These are atmospheric ranks, not record probabilities.

Using the [pinned annual Ridgecast files](https://github.com/cjessett/ridgecast/tree/0c8c773b783cdd446e41c572e6c376b07cbb59ac) through December 12, 2026, F1 and F2 yielded 272 recorded triangle days. 219 had complete Santa Barbara features, including 25 of 27 days with a triangle ≥100 km. Within 18 year-months with both groups, 25 exceptional and 87 ordinary triangle days were comparable. Averaging within-month differences equally, exceptional days had:

- 1.28 m/s per km less 4,000–5,000 ft vector shear at 11 AM.
- 40 m greater peak 10 AM–3 PM boundary layer depth.
- 0.60 MJ/m² more incident solar energy by 3 PM.
- 0.24 m/s greater absolute along-range wind at 5,000 ft at 11 AM.

These are exploratory associations, conditional on uploaded triangles. They do not control for pilot selection, participation or correlated weather days. Absolute along-range wind went opposite to the index's assumed preference. Do not tune weights on this comparison and report the same period as independent validation.

The rolling seasonal comparison scored 104 held-out days with 15 events. Brier score was 0.12431 for month alone and 0.12389 with the atmospheric index. This small difference does not establish useful predictive skill. This used retrospective weather. It cannot establish performance at a forecast lead time.

## Reproduction

From a checkout of main, place a separate checkout of the linked weather-data revision at data/weather. Run:

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.pipeline.audit data/weather/hrrr
```

For the flight comparison, normalize the 11 annual snapshots with parse_snapshots, without the rolling file, and pass the resulting flights and coverage to summarize_days. Filter to REGION. Use the regional best_triangle_km for each matching local day, leaving missing cases null. For each weather date call x3.daily with the Santa Barbara surface and profile, W2 point and that maximum. Pass all 4,006 daily rows to x3.analyze. Aggregate contrasts with equal weight per year-month. No flight count threshold was applied.
