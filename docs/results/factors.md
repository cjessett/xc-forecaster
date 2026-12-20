# Santa Barbara · What distinguished 100 km triangle days?

**The clearest difference was lighter wind at 5,000 ft MSL at 3 PM.** In matched year-months, the mean was 4.8 mph on exceptional days and 8.1 mph on other recorded triangle days. The 3.3 mph gap persisted at 3.1 mph after removing Dec 6, 2026. The estimated 95% month-bootstrap interval for the original difference was 1.6 to 4.9 mph lighter. Wind speed in the afternoon was more informative than the change since morning.

## What was counted

F1/F2 yielded 272 Pacific days with a recorded triangle at EJ Bowl, Skyport or VOR. A day counts once. The event is a best recorded triangle ≥100 km. Both triangle classes count. We augmented 260 days with some Santa Barbara 11 AM pressure data using fresh HRRR 9 AM and 3 PM analyses for all nine points. 12 days lacked that 11 AM coverage. No pilot reports or tracks were used.

| 3 PM wind at 5,000 ft | Days ≥100 km | All recorded triangle days with wind | Observed share |
|---|---:|---:|---:|
| Below 5 mph | 14 | 84 | 16.7% |
| 5 to under 10 mph | 11 | 111 | 9.9% |
| At least 10 mph | 2 | 65 | 3.1% |

These descriptive bins were chosen after inspecting the results. They pool all months and condition on a recorded triangle. They are unsuitable as launch thresholds or unconditional probabilities. Pilot turnout, route choice and missing uploads can change these rates.

## Matched comparison

Compare means within each year-month with both outcomes and then give each such month equal weight. The 18 informative months contained 25 exceptional and 87 other triangle days. This is a subset of the raw frequency table. There is no matching on pilot identity. Shuffle the event labels 4,999 times within each month preserving event counts. Use a two-sided plus-one permutation p-value and Holm adjustment for all 19 comparisons. Bootstrap whole month contrasts with replacement for the interval. Nearby weather days may be correlated. The tests assume exchangeability within months and are exploratory.

Wind is true east/north projected on the approximate Santa Barbara ridge axis. Inland is positive toward land, so a less negative value indicates weaker offshore flow. Ridge lapse and shear span 4,000–5,000 ft MSL. Pressure features and single-time winds use 11 AM unless labeled. Changes run from 9 AM to 3 PM except morning growth (9–11) and afternoon depth change (11–3). Top is height MSL, depth is AGL. Energy is signed since estimated sunrise through 3 PM for solar and 10 AM for sensible heat. The model sees archived analyses, not forecasts available at launch.

| Variable | ≥100 km | Other | Difference | Nominal p | Holm p |
|---|---:|---:|---:|---:|---:|
| 3 PM wind mph | 4.79 | 8.08 | -3.28 | 0.0010 | 0.0190 |
| Ridge lapse °C/km | 6.94 | 5.99 | 0.95 | 0.0150 | 0.2700 |
| Vector shear m/s/km | 2.76 | 4.04 | -1.28 | 0.0280 | 0.4760 |
| Inland wind mph | -0.56 | -3.06 | 2.50 | 0.0344 | 0.5504 |
| Wind speed change mph | -1.62 | 0.37 | -2.00 | 0.1116 | 1.0000 |
| 3 PM inland mph | -3.03 | -4.84 | 1.81 | 0.1254 | 1.0000 |
| Wind mph | 5.99 | 7.42 | -1.43 | 0.1482 | 1.0000 |
| Solar MJ/m² | 14.77 | 14.17 | 0.60 | 0.1970 | 1.0000 |
| Sensible MJ/m² | 0.09 | 0.04 | 0.05 | 0.3218 | 1.0000 |
| Inland change mph | -3.08 | -2.05 | -1.03 | 0.3580 | 1.0000 |
| Morning top change m | 261.74 | 220.80 | 40.94 | 0.4234 | 1.0000 |
| Peak daytime depth m | 705.07 | 665.29 | 39.78 | 0.4418 | 1.0000 |
| 850–700 hPa lapse °C/km | 4.56 | 4.87 | -0.31 | 0.4800 | 1.0000 |
| Absolute along-ridge wind mph | 5.06 | 4.53 | 0.53 | 0.5406 | 1.0000 |
| 10 AM top m | 1367.23 | 1357.88 | 9.36 | 0.8180 | 1.0000 |
| Along-ridge wind mph | -2.10 | -1.89 | -0.21 | 0.8682 | 1.0000 |
| 5,000 ft temperature °C | 10.32 | 10.48 | -0.16 | 0.8822 | 1.0000 |
| Wind vector change magnitude mph | 7.42 | 7.31 | 0.10 | 0.9334 | 1.0000 |
| Afternoon top change m | 13.15 | 12.06 | 1.09 | 0.9840 | 1.0000 |

## Do the patterns generalize?

All scoring comparisons share 219 complete days with 25 events. Train on earlier July–June seasons only once 50 training dates and at least five examples per class exist. This gives 167 held-out dates with 17 events across five seasons ending 2023–2027, the last one partial. Standardize within each training fold. Fit logistic regression with fixed L2 penalty 5 on all coefficients except the intercept. Include sine and cosine of calendar month throughout. Compare a two-variable fit with and without the product of its standardized inputs. Lower Brier scores are better. This baseline differs from X3's monthly frequency comparison.

| Predictors added to calendar | Without product | With product |
|---|---:|---:|
| None | 0.09214 | — |
| 3 PM wind speed | 0.08902 | — |
| Ridge lapse and shear | 0.09029 | 0.08961 |
| Ridge lapse and inland wind | 0.09306 | 0.09292 |
| Morning growth and shear | 0.09195 | 0.09365 |
| Ridge lapse and wind vector change | 0.09126 | 0.09013 |

Afternoon speed beat calendar alone in four of five seasons. The improvement is modest and selected from multiple candidates. No tested interaction beat afternoon speed alone. An exploratory sensitivity check adding the number of triangle pilots and maximum prior F3 rank changed the baseline to 0.08571 and the afternoon wind score to 0.08307. Those same-day participation controls are unavailable for forecasting. The sensitivity check uses prior-day ranks as of each flight date. No rank or participation input enters the weather-only fits.

## December 6 example

5,000 ft wind speed was 6.7, 7.4 and 0.9 mph at Santa Barbara at 9, 11 and 15 Pacific respectively. At those times Ojai had 8.5, 9.7 and 4.9 mph and Fillmore had 15.8, 18.6 and 14.4 mph. The local pattern did not extend uniformly east. No route is inferred. The 11 AM local ridge lapse was 8.31 °C/km and shear 1.67 m/s/km.

## Reproduce

Use [weather-data at 8d9de19](https://github.com/cjessett/xc-forecaster/tree/8d9de19cadab51cbed7eeb1d8f39f35c4178f304) under data/weather and [Ridgecast at 0c8c773](https://github.com/cjessett/ridgecast/tree/0c8c773b783cdd446e41c572e6c376b07cbb59ac) under data/ridgecast. Only history-2016.json through history-2026.json are used. The extra-hours files cover the dates in config/profile-days.txt and contain weather alone. Do not use that selected subset as an all-weather percentile reference.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.analysis.factors data/weather/hrrr data/ridgecast data/weather/extra-hours
```

The command prints aggregate contrasts, diagnostics by fold, the no-record-day check and the raw speed bins. For operational use, evaluate the candidate predictors against archived as-issued forecasts by horizon on fresh data before relying on them.
