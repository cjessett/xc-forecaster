# R3-ifs-recent • Santa Barbara three-day wind replay

## Comparison plan

Follow the [ENS availability audit](ens-coverage.md) and [global wind protocol](global-replay.md). Take the 147 sampled target days from October 7, 2024 onward. Use 00 UTC issues three dates earlier, valid 18 UTC at 90 hours. Require the archived index and field timestamps by 08 Pacific on the issue date. Modification times proxy for availability. Retain previously validated AWS IFS pairs and request only missing deterministic pairs from the Google mirror. Do not use a later cycle, analysis, or partial wind pair.

Compare calendar, GFS and IFS 850 hPa wind speed plus east and north components. Measure strict recorded Santa Barbara triangles over 100 km using the pinned Ridgecast metadata behind config/outlook.csv. Test seasons ending June 2026 and partial 2027 with earlier seasons only, at least 40 recorded training days, five cases per class and ten recorded test days. Require the same support for each comparison. Rank ten recorded days per season, breaking ties by earlier date. Also compare the ten lightest winds.

For alerts, use the inclusive training rank above 75% as in the watch study and separately count recorded false alerts and sampled unknowns. For a secondary test, refit the smaller GFS watch score on those same earlier dates, then add the three IFS wind predictors. Keep its original blended distance and binary target. This is a matched day-three component test. The live watch uses a longer history and also consults day two. Do not choose a new threshold or change deployment. Repeat excluding the record day.

## Results • December 21, 2026

Keep the live model unchanged. All 147 dates matched, including 26 AWS and 121 Google IFS issues. The first season trained on 44 recorded days with five events and tested on 31 recorded days plus 23 unknowns. The next trained on 75 with nine events and tested on 21 recorded days plus six unknowns. The seven held-out events span just six calendar weeks.

| Three-day fit | Hits /7 | Wilson 95% recall | Known false /45 | Unknown flags /29 | Hits in 20 picks | Hits without Dec 6 /6 |
|---|---:|---:|---:|---:|---:|---:|
| Calendar | 1 | 3–51% | 4 | 5 | 6 | 1 |
| Calendar + GFS wind | 0 | 0–35% | 1 | 10 | 5 | 0 |
| Calendar + IFS wind | 0 | 0–35% | 3 | 5 | 5 | 0 |
| Smaller GFS watch | 4 | 25–84% | 3 | 5 | 6 | 3 |
| Smaller GFS watch + IFS wind | 2 | 8–64% | 3 | 4 | 6 | 1 |

The lightest ten winds per season captured one event for GFS and three for IFS. Retrospective top-ten counts use all recorded days in each season. They cannot measure alert performance at a fixed cutoff. The models can order days well while failing to cross the alert threshold.

Adding IFS wind to the smaller GFS watch changed recall by −29 percentage points (paired 95% weekly bootstrap −57 to 0) and known false-alert rate by 0 points (−7 to +7). With seven events, these exploratory data cannot settle whether other IFS variables or leads help. Unknowns lack recorded outcomes. Event probabilities remain withheld.

## Reproduction

Run from the repository root with the locked environment.

```sh
PYTHONPATH=src uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.ifs_recent
```

The offline report reproduced the raw comparison byte for byte. The [paired inputs](../../config/ifs-wind.csv) contain only daily forecast features and availability metadata. Winds are in m/s. The cooling column is the GFS temperature difference from 900 to 850 hPa (900 minus 850). The cooling_500 column is the three-hour temperature drop at 500 hPa. Both are in K. SHA-256 is 34d4c4676de1c61fcea22888f2a74c3ac9c6d73f99ce807003b3074e19284f0f.

Original inputs were [wind-IFS-3](https://github.com/cjessett/xc-forecaster/actions/runs/50618406687), [calendar-profiles](https://github.com/cjessett/xc-forecaster/actions/runs/50655216833) and [issued-synoptics](https://github.com/cjessett/xc-forecaster/actions/runs/50664386310). The bounded collector used three workers, a 900-second timeout and ecCodes 2.50.1. No repeat downloads are needed. Source © ECMWF Open Data, CC BY 4.0, nearest-point extraction and derived speeds. NOAA GFS data and pinned Ridgecast archive metadata only.
