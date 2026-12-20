# Identifying Santa Barbara days with a recorded triangle over 100 km

The target is at least one recorded triangle strictly greater than 100 km. Exactly 100 counts below the cutoff. A day without a triangle is unknown. This differs from D2's single-flight probabilities. Rank days separately from the predicted median distance for an experienced pilot.

Fit ridge logistic regression to earlier July–June seasons with both kinds of recorded triangle days. Require ten days per class. Use month sine and cosine, 11 AM Pacific HRRR 5,000 ft MSL speed, inland component and absolute along-ridge component (m/s), 4,000–5,000 ft shear (m/s/km) and lapse rate (°C/km). Convert scores to ranks against earlier complete weather days under the same fit. Withhold probabilities. Same-day participation never enters the predictors.

## Retrospective comparison

Use the same 1,257 dates as the published XC rank across seasons ending 2024, 2025, 2026 and partial 2027 through December 12. Select the highest tenth per season (rounded to nearest day), with earlier dates winning ties. This is a retrospective ranking budget. It requires seeing the full season to select the top tenth and cannot serve as a live trigger.

| Ranking | 2024 | 2025 | 2026 | 2027 partial | Captured / 15 | No recorded triangle among 125 selections |
|---|---:|---:|---:|---:|---:|---:|
| Published XC | 0 | 0 | 3 | 0 | 3 | 112 |
| Month alone | 0 | 2 | 0 | 1 | 3 | 104 |
| Ridge profile | 1 | 1 | 2 | 1 | 5 | 105 |

The ridge screen missed 10 of 15. Of 20 selections with triangle results, 5 exceeded 100 km and 15 fell short. The published ranking had 3 of 13. Treat the other selections as unknown. Among only recorded triangle days the top ten per season caught 9 of 15 versus 5 for XC and 7 for calendar. That denominator is unavailable before launch.

December 6 rose from 21st to third of 163. Excluding it from evaluation gave 4 versus 3 hits (calendar 2) across 14 events. This sensitivity does not remove feature-selection bias. We screened alternative feature sets on the same seasons including X3 alone, combined surface and profile features, and 850–700 hPa lapse. The best candidate may be optimistic and regressed in 2026. No untouched forecast holdout, public alert or accuracy guarantee.

Rebuild the pinned historical export as in docs/operations.md. Run

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.analysis.exceptional inputs/weather/hrrr inputs/flights output
uv run --offline --locked pytest -q
```

The two outputs include and exclude the record date. Next evaluate as-issued HRRR profiles at fixed cutoffs, logging preselected ranks before outcomes. Compare equal alert budgets, known misses, unknown dates and cluster uncertainty. Keep the public XC rank unchanged during this evaluation.
