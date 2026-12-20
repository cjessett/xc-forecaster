# R3-leads • Frozen forecast comparison

- [x] Fix the score definition, source cutoffs and date lists before analysis.
- [x] Replay the full site horizon (HRRR days 0–1, GFS days 0–15).
- [x] Compare to calendar on 135 recorded and 72 sampled unknown days. Report missing issues separately.
- [x] Check later Ridgecast metadata on completed dates December 14–19 separately.
- [ ] Require a fresh season with sufficient event support before changing guidance.

Use the [profile evaluation dates](profile.md) and [depth decision](depth.md). For every offset train on the same earlier seasons of the site's original HRRR day-zero or GFS day-three reference table. Apply frozen fits to target-lead weather, with no offset-specific refitting. Compare the existing feature sets and the smaller GFS vector (850 hPa speed in m/s, 900 minus 850 hPa temperature and three-hour 500 hPa cooling in K). Use the earlier-season upper-quartile alert rule, top ten recorded dates per season, strict over-100 km labels and sensitivity without December 6. Evaluate each lead separately. Do not pool repeated outcomes.

Use 06Z HRRR valid 11 Pacific, 00Z GFS valid 18Z and 15Z, available by 08 Pacific on the respective issue date. Reuse the existing day-zero HRRR and day-three GFS snapshots for historical evaluation and [day-five and day-seven gradient inputs](https://github.com/cjessett/xc-forecaster/actions/runs/50619199447) where present. The new collector takes only fields needed for scoring. Reuse completed files if interrupted. Six workers, one offset at a time, five-failure stop per offset and one 105-minute extraction budget. Never run two collections concurrently.

Use the [Ridgecast data snapshot](https://github.com/cjessett/ridgecast/tree/25568668cbddf22a1d2d6fa7d7cb11b45afa7212) recent metadata only for the later six dates. Exclude the unfinished day. These dates are in the same partial season, with one recorded non-event and five unknowns. This can check availability and alert burden only. The [IFS archive](global-wind.md) lacks sufficient coverage and has no deployed scorer.

## December 20, 2026 • Results and decision

Keep the deployed scoring unchanged. The smaller GFS candidate merits a fresh test at two and three days. It caught ten events at each lead, but only day three also improved the equal-budget ranking. At day seven both GFS versions caught two events versus five for calendar. Selecting a different winner at every offset would overfit these same 15 events.

The [issued run](https://github.com/cjessett/xc-forecaster/actions/runs/50687773470) produced 3,419 of 3,420 requested forecasts. [One validated retry](https://github.com/cjessett/xc-forecaster/actions/runs/50693872902) recovered March 13, 2026 at GFS day 14 after a response size error. Reusing 414 existing forecasts gave 3,834 complete date and offset combinations. There were zero missing issues after recovery.

Train on 61, 100, 144 and 175 recorded dates from earlier seasons. Within each offset there are 15 recorded events strictly over 100 km, 120 known negatives and 72 sampled unknowns. The 40 picks are retrospective top tens per season. The final column omits the record day and counts threshold hits. Intervals are 95% Wilson intervals on recall. The calendar row applies at every lead.

| Fit | Days ahead | Hits /15 | Recall interval | Known false | Unknown flags | Hits in 40 picks | Hits /14 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Calendar | All | 5 | 15–58% | 36 | 13 | 7 | 4 |
| HRRR | 0 | 7 | 25–70% | 25 | 6 | 9 | 6 |
| HRRR | 1 | 9 | 36–80% | 33 | 9 | 8 | 8 |
| GFS | 0 | 6 | 20–64% | 27 | 16 | 8 | 5 |
| GFS | 1 | 4 | 11–52% | 26 | 16 | 7 | 3 |
| GFS | 2 | 6 | 20–64% | 23 | 19 | 8 | 5 |
| GFS | 3 | 8 | 30–75% | 26 | 16 | 10 | 7 |
| GFS | 4 | 5 | 15–58% | 24 | 15 | 5 | 5 |
| GFS | 5 | 8 | 30–75% | 26 | 15 | 9 | 7 |
| GFS | 6 | 8 | 30–75% | 31 | 19 | 8 | 7 |
| GFS | 7 | 2 | 4–38% | 29 | 16 | 4 | 2 |
| GFS | 8 | 5 | 15–58% | 27 | 14 | 8 | 5 |
| GFS | 9 | 5 | 15–58% | 31 | 10 | 6 | 4 |
| GFS | 10 | 5 | 15–58% | 24 | 12 | 6 | 5 |
| GFS | 11 | 6 | 20–64% | 21 | 12 | 8 | 6 |
| GFS | 12 | 3 | 7–45% | 25 | 16 | 5 | 3 |
| GFS | 13 | 5 | 15–58% | 20 | 15 | 7 | 4 |
| GFS | 14 | 4 | 11–52% | 20 | 15 | 6 | 4 |
| GFS | 15 | 4 | 11–52% | 28 | 11 | 5 | 4 |
| Smaller GFS | 0 | 5 | 15–58% | 20 | 5 | 10 | 5 |
| Smaller GFS | 1 | 6 | 20–64% | 20 | 10 | 8 | 5 |
| Smaller GFS | 2 | 10 | 42–85% | 24 | 11 | 8 | 9 |
| Smaller GFS | 3 | 10 | 42–85% | 19 | 7 | 11 | 9 |
| Smaller GFS | 4 | 3 | 7–45% | 18 | 6 | 7 | 3 |
| Smaller GFS | 5 | 6 | 20–64% | 18 | 7 | 9 | 5 |
| Smaller GFS | 6 | 3 | 7–45% | 25 | 7 | 8 | 2 |
| Smaller GFS | 7 | 2 | 4–38% | 15 | 12 | 5 | 2 |
| Smaller GFS | 8 | 5 | 15–58% | 25 | 9 | 6 | 4 |
| Smaller GFS | 9 | 3 | 7–45% | 19 | 5 | 5 | 2 |
| Smaller GFS | 10 | 3 | 7–45% | 17 | 8 | 5 | 3 |
| Smaller GFS | 11 | 3 | 7–45% | 12 | 9 | 9 | 3 |
| Smaller GFS | 12 | 0 | 0–20% | 21 | 10 | 4 | 0 |
| Smaller GFS | 13 | 4 | 11–52% | 23 | 11 | 6 | 3 |
| Smaller GFS | 14 | 4 | 11–52% | 13 | 5 | 8 | 4 |
| Smaller GFS | 15 | 5 | 15–58% | 16 | 9 | 7 | 4 |

For smaller GFS minus deployed GFS, paired 95% recall differences span 0 to +57 percentage points at day two and 0 to +29 at day three. Versus calendar the corresponding intervals are −7 to +69 and −7 to +68. Resampling the 14 event weeks conditions on these fitted scores. It cannot account for feature selection or comparisons across many leads. No offset reached 13 hits with fewer than 30 known false alerts.

### Later dates and independent validation

The six later dates contain zero recorded events, so recall is undefined. Of 18 deployed offsets, four flagged the one known negative (GFS days 7, 9, 10 and 11). The smaller GFS flagged it at days 10, 12 and 13. Across the five unknown dates, HRRR flagged one at day zero and two at day one. At GFS day three both fits flagged one unknown date. Other offsets are in the [aggregate scorecard](https://github.com/cjessett/xc-forecaster/actions/runs/50693872902/artifacts/17392764072). Repeated forecasts of one date do not supply additional independent cases.

Keep probabilities withheld. An untouched July–June season after the current season is not yet available. For the next prospective test, lock the reference through the end of this season, keep these methods and thresholds fixed before inspecting subsequent outcomes, and preserve all missing forecasts. Compare the two leads separately against both baselines and retain false and unknown counts. Require additional seasons if too few exceptional dates support a conclusion.

### Reproduction

[Check frozen lead scores](../../.github/workflows/check-leads.yml) reads the original artifacts and the single recovered forecast, with no new weather requests. Artifacts expire after retention. Use the pinned Ridgecast revision above and extract the [original inputs](profile.md#reproduce), [leads](https://github.com/cjessett/xc-forecaster/actions/runs/50687773470/artifacts/17392943137) and [repair](https://github.com/cjessett/xc-forecaster/actions/runs/50693872902/artifacts/17393099517) under inputs with the repair file in leads/GFS-14.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.leads inputs/cal inputs/syn inputs/windows inputs/leads inputs/ridge/flights.json
```
