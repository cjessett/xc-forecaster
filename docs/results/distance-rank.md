# V3-distance · Morning and three-day triangle replay

Keep both candidates in research. Distance assistance gave a small morning gain sensitive to the training period. Three-day alerts traded more false alarms for more hits.

## Reproduce offline

Use Ridgecast [metadata snapshot](https://github.com/cjessett/ridgecast/tree/0c8c773b783cdd446e41c572e6c376b07cbb59ac) history-2016.json through history-2026.json in flights/. Extract [training-comparison](https://github.com/cjessett/xc-forecaster/actions/runs/50618996431) into morning/ and [gradient-3](https://github.com/cjessett/xc-forecaster/actions/runs/50619199447) into three/. Use the original inputs before artifact expiry. No fresh collection or IFS replay in this experiment.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.distance_rank flights morning/profiles three
```

Use 06Z HRRR valid 11 AM local and 00Z GFS f090 valid 18Z. Require availability by 8 AM Pacific on the morning or three calendar days earlier, respectively. Use the same [HRRR](transfer.md) and [GFS](global-wind.md) predictors as the binary fits. Keep the cyclic month terms. For distance assistance fit the mean of the strict event indicator and best recorded triangle km divided by 100 capped at one. This soft target rewards near misses during training only. Never interpret its score as an event probability.

## Rolling results

Train before each July on recorded Santa Barbara triangle days. The July 2021 common start gives 61, 100, 144 and 175 training days. Full HRRR adds seven early dates. The 399 available HRRR files include 203 recorded dates and 196 sampled dates without outcomes. GFS has all 196 common recorded dates. Each method tests the same 39, 44, 31 and 21 recorded dates in seasons ending 2024–27, last partial. Event counts are 3, 5, 4 and 3 strictly above 100 km.

Top ten per season is retrospective with chronological ties. Every miss among 40 picks is a known false alarm. Separately, freeze a threshold at sorted training score index floor(0.75 × training count), zero based, and flag ties. This approximates ten alerts per 40 recorded days without seeing future scores. It differs from the earlier sampled-weather threshold. Unknown flags are among 115 additional sampled HRRR dates. GFS has no comparable sample.

| Training and method | Top 40 hits / 15 | Threshold hits / 15 | Known false | Unknown flags |
|---|---:|---:|---:|---:|
| Common calendar | 7 | 6 | 39 | unavailable for GFS, 20 HRRR |
| Common HRRR binary | 7 | 6 | 29 | 10 |
| Common HRRR assisted | 9 | 7 | 25 | 10 |
| Full HRRR binary | 8 | 7 | 27 | 13 |
| Full HRRR assisted | 8 | 7 | 25 | 10 |
| GFS binary | 8 | 4 | 23 | unavailable |
| GFS assisted | 8 | 6 | 28 | unavailable |

Excluding December 6, common HRRR assisted caught 8/14 versus 6/14 binary at equal budget. GFS caught 7/14 either way. Threshold hits were 6 vs 5 morning and 5 vs 4 three days out, with unchanged false and unknown counts.

Wilson 95% intervals for 9/15 and 8/15 are 36–80% and 30–75% assuming independent events. Resampling 14 event weeks with fixed selections gives a common morning top-ten gain interval of 0 to 29 percentage points over binary and −21 to +47 over calendar. GFS threshold gain spans 0 to 33 points. These conditional intervals omit refitting and model selection. The common start sensitivity was explored after the full-history run. Adding GFS fields to common morning predictors caught 7/15 binary and 6/15 assisted. Adding a wind speed × temperature difference term to GFS caught 7/15 with either target. Neither exploratory variant was retained.

Neither absence of a recorded triangle nor an uncollected forecast establishes failure. Alert burden across all calendar days remains unknown. Verify on fresh seasons with weather sampled independently of participation before considering deployment.
