# R3-leads • Frozen forecast comparison

- [x] Fix the score definition, source cutoffs and date lists before analysis.
- [ ] Replay the full site horizon (HRRR days 0–1, GFS days 0–15).
- [ ] Compare to calendar on 135 recorded and 72 sampled unknown days. Report missing issues separately.
- [ ] Check later Ridgecast metadata on completed dates December 14–19 separately.
- [ ] Require a fresh season with sufficient event support before changing guidance.

Use the [profile evaluation dates](profile.md) and [depth decision](depth.md). For every offset train on the same earlier seasons of the site's original HRRR day-zero or GFS day-three reference table. Apply frozen fits to target-lead weather, with no offset-specific refitting. Compare the existing feature sets and the smaller GFS vector (850 hPa speed in m/s, 900 minus 850 hPa temperature and three-hour 500 hPa cooling in K). Use the earlier-season upper-quartile alert rule, top ten recorded dates per season, strict over-100 km labels and sensitivity without December 6. Evaluate each lead separately. Do not pool repeated outcomes.

Use 06Z HRRR valid 11 Pacific, 00Z GFS valid 18Z and 15Z, available by 08 Pacific on the respective issue date. Reuse the existing day-zero HRRR and day-three GFS snapshots for historical evaluation and [day-five and day-seven gradient inputs](https://github.com/cjessett/xc-forecaster/actions/runs/50619199447) where present. The new collector takes only fields needed for scoring. Reuse completed files if interrupted. Six workers, one offset at a time, five-failure stop per offset and one 105-minute extraction budget. Never run two collections concurrently.

Use the [Ridgecast data snapshot](https://github.com/cjessett/ridgecast/tree/25568668cbddf22a1d2d6fa7d7cb11b45afa7212) recent metadata only for the later six dates. Exclude the unfinished day. These dates are in the same partial season, with one recorded non-event and five unknowns. This can check availability and alert burden only. The [IFS archive](global-wind.md) lacks sufficient coverage and has no deployed scorer.
