# F3 · Prior pilot performance

Call pilot_history on private F1 rows from the Santa Barbara region. The output key is pilot_id, Pacific day, route. Keep these rows private. Each pilot contributes their longest recorded flight per route per day across EJ Bowl, Skyport and VOR. A repeat flight cannot add another day of experience. Triangle and free-distance histories are independent.

For each route, rank pilots with at least three prior recorded days. Shrink each mean toward the prior route-wide pilot-day mean by adding five equivalent days at that mean. The percentile is 100 × zero-based average tied position divided by (eligible pilots − 1). Assign 50 for insufficient history or no comparison group. Retain prior_count to distinguish cold starts. These are initial choices, not optimized parameters. Use prior_days=0 for the unadjusted baseline.

All pilots on a date are scored before any result that day is ingested. For validation, pass freeze_day as the first withheld ISO Pacific date, including when scoring a whole test season. Set the cutoff earlier if publication lag demands it. The output only covers observed pilot/day/routes. Never infer future participation from the records. Scores combine skill, route selection, glider, favorable-day selection and reporting behavior, so they cannot isolate intrinsic pilot ability.

## Historical baseline check

Run F1 on the eleven annual history files, 2016–2026, at [Ridgecast revision 0c8c773](https://github.com/cjessett/ridgecast/tree/0c8c773b783cdd446e41c572e6c376b07cbb59ac), without the rolling recent file. Filter to Pacific dates 2016-01-01 through 2026-12-12 inclusive. The parser flagged 15 date-bucket discrepancies across the inputs. Use the Pacific date derived from launch UTC. Retained 2,967 regional flights. Ordinary rolling ranks covered 312 of 577 triangle pilot-days and 1,441 of 2,227 free-distance pilot-days with three or more prior days.

For each season ending 2022 through 2026, freeze on July 1 of the preceding year. Keep that season's rows with prior_count ≥ 3 and join their daily maximum distance by pilot, day and route. Pool the held-out pilot-days and compare median km. Rank ≥ 90 refers to the historical eligible pilot population. Those pilots may appear more frequently among subsequent uploads.

| Route | Prior weight | Eligible pilot-days | Median km | Rank ≥90 pilot-days | Distinct high-rank dates | High-rank median km |
|---|---:|---:|---:|---:|---:|---:|
| Triangle | 0 | 188 | 45.64 | 38 | 34 | 59.23 |
| Triangle | 5 | 188 | 45.64 | 38 | 34 | 59.23 |
| Free | 0 | 768 | 14.99 | 127 | 108 | 26.84 |
| Free | 5 | 768 | 14.99 | 193 | 157 | 24.57 |

These descriptive comparisons do not demonstrate a gain from shrinkage. The groups differ in composition, recorded days are correlated and weather has not been adjusted for. Keep both baselines for later validation. No publication timestamps were available to simulate upload delay.
