# Santa Barbara to Fillmore winds on 100 km triangle days

**Light afternoon coastal wind was the most promising addition to the [Santa Barbara comparison](factors.md).** Adding the 3 PM mean for Montecito, Carpinteria and Rincon reduced held-out Brier loss by just 0.9% relative to using the calendar and Santa Barbara wind. The proposed morning eastbound and afternoon westbound wind pattern showed little separation. Keep coastal speed as a candidate for independent testing.

## Which days entered the analysis?

Of 272 days with recorded triangles from EJ Bowl, Skyport or VOR, 260 had supplemental weather and 229 had complete HRRR winds at all nine points at 9 AM, 11 AM and 3 PM Pacific at 5,000 ft MSL. The day's longest recorded triangle reached 100 km on 25 of those 229 days. The other days also had recorded triangles. Participation, pilot ability and reporting can affect this comparison.

For the wind comparisons, 18 year-months contained both kinds of days, covering 25 exceptional days and 87 others. Each month contributed equally. The table shows group means and exceptional minus other in mph. Intervals are pointwise 95% paired month bootstrap intervals. Two-sided permutation tests shuffle labels within year-month. Both use 4,999 draws. Holm adjustment covers the 17 new wind comparisons. The previously studied Santa Barbara baseline is shown separately.

## Results by wind measure

Coast excludes Santa Barbara. Central averages Casitas, Ojai and Upper Ojai. East averages Santa Paula and Fillmore. Each section averages wind speeds. Along is the signed mean eastward component along local ridge bearings across all nine points. Cross is the largest absolute perpendicular component. Shift subtracts 3 PM along from 11 AM along.

Outbound and return are the strongest opposing components anywhere along hypothetical eastbound (11 AM) and westbound (3 PM) legs, floored at zero. Worst leg takes the greater of the two. The archive provides no track or intended route, so these scenarios cannot measure a pilot's actual headwind.

| Measure and local hour | ≥100 km | Other | Difference (95% interval) | Holm p | Brier | Seasons improved |
|---|---:|---:|---:|---:|---:|---:|
| sb15 | 4.79 | 8.08 | -3.28 (-4.89, -1.57) | — | 0.08872 | — |
| coast9 | 6.54 | 7.92 | -1.38 (-3.58, +0.88) | 1.0000 | 0.08943 | 2/5 |
| central9 | 7.20 | 8.64 | -1.44 (-4.04, +0.96) | 1.0000 | 0.08962 | 2/5 |
| east9 | 11.19 | 12.81 | -1.63 (-5.10, +1.63) | 1.0000 | 0.08960 | 2/5 |
| coast11 | 5.85 | 7.70 | -1.85 (-3.29, -0.47) | 0.8866 | 0.08933 | 2/5 |
| central11 | 5.72 | 8.05 | -2.33 (-4.21, -0.44) | 0.5122 | 0.08941 | 3/5 |
| east11 | 9.54 | 12.36 | -2.82 (-6.12, +0.31) | 1.0000 | 0.08953 | 2/5 |
| cross11 | 8.75 | 12.77 | -4.02 (-6.69, -1.43) | 0.1624 | 0.08954 | 2/5 |
| along11 | -3.45 | -3.49 | +0.04 (-2.60, +2.89) | 1.0000 | 0.08996 | 1/5 |
| outbound | 6.61 | 7.48 | -0.87 (-3.50, +1.68) | 1.0000 | 0.09033 | 1/5 |
| coast15 | 4.33 | 7.71 | -3.38 (-5.03, -1.70) | 0.0272 | 0.08793 | 4/5 |
| central15 | 3.71 | 6.81 | -3.11 (-4.36, -1.97) | 0.0630 | 0.08825 | 4/5 |
| east15 | 6.68 | 9.74 | -3.06 (-5.61, -0.48) | 0.5688 | 0.08960 | 3/5 |
| cross15 | 6.98 | 11.16 | -4.18 (-6.29, -2.24) | 0.0352 | 0.08945 | 2/5 |
| along15 | -0.99 | -1.04 | +0.05 (-2.30, +2.43) | 1.0000 | 0.08934 | 0/5 |
| return | 2.42 | 3.11 | -0.69 (-2.15, +0.81) | 1.0000 | 0.08905 | 2/5 |
| shift | -2.46 | -2.45 | -0.01 (-1.45, +1.78) | 1.0000 | 0.08966 | 2/5 |
| worst_leg | 7.48 | 8.95 | -1.47 (-3.55, +0.60) | 1.0000 | 0.09090 | 1/5 |

## What did geography add?

The Brier columns use a different comparison from the matched means. We fit regularized logistic regressions on earlier July–June seasons with at least 50 training days and five outcomes of each class. Each model adds one row's predictor to the annual calendar terms and Santa Barbara 3 PM speed (sb15). Lower mean squared probability error is better. The pooled scores weight each of 167 held-out days equally, including 17 events. Calendar alone scored 0.09176. Adding both headwinds together to sb15 scored 0.09074. The 3 PM crosswind separated the groups but failed to improve on sb15 overall.

| Season ending | Days | Events | Calendar + sb15 | Also coast15 | Also both headwinds instead of coast15 |
|---|---:|---:|---:|---:|---:|
| 2023 | 32 | 2 | 0.06263 | 0.06204 | 0.06595 |
| 2024 | 39 | 3 | 0.06778 | 0.06870 | 0.06953 |
| 2025 | 44 | 5 | 0.10272 | 0.10178 | 0.10334 |
| 2026 | 31 | 4 | 0.10899 | 0.10747 | 0.11325 |
| 2027 | 21 | 3 | 0.10810 | 0.10524 | 0.10827 |

The final season is partial. The matched p-values test group differences only. We screened multiple models on the same seasons, so the best score may be optimistic. These retrospective HRRR analyses cannot establish forecast skill. Test the coastal feature on fresh as-issued forecasts by lead time before changing production probabilities.

## Sensitivity checks

- On December 6, 2026 (144.099 km), 3 PM speeds averaged 0.7 mph along the coast, 5.2 mph centrally and 13.1 mph in the east. A calm coast coexisted with substantial wind farther inland.
- Removing that day left a 3.13 mph coastal difference over 17 matched months (Holm p = 0.0736). Adding coastal speed still improved four of five seasons, with pooled loss falling from 0.08554 to 0.08505.
- At ≥120 km there were only nine events across eight matched months. Coastal means were 3.07 versus 8.28 mph (Holm p = 0.1224). Only three events reached the two held-out seasons. This is too sparse to estimate record-day odds reliably.

## Reproduce

Use the [pinned weather and Ridgecast inputs](factors.md#reproduce) in the same directories. The command prints aggregate results, fold scores and the December 6 weather example.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.analysis.corridor data/weather/hrrr data/ridgecast data/weather/extra-hours
uv run --offline --locked pytest -q tests/test_corridor.py
```
