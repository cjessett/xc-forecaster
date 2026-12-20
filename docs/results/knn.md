# N1-knn · Do weather neighbors improve XC rankings?

Keep the current scorer. Nearest neighbors remain useful for explanations. Freeze the smaller three-day GFS vector for fresh validation. The apparent gain came from testing several combinations on the same dates.

Use the [calendar](calendar-fill.md), [synoptic](synoptic.md) and [window](window.md) artifacts in separate folders and the pinned aggregate outlook.csv. No flight downloads needed.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.analysis.knn calendar synoptic windows
uv run --offline --locked pytest -q
```

Both models use the original issues and 8 AM availability cutoffs. Of 268 dates, 61 seed the first fit and 135 recorded plus 72 sampled unknown days enter four July–June test seasons ending 2024–27 (last partial). Require at least 40 earlier recorded days with five of each class and ten recorded test days per season. No unknown outcomes enter training. Use only prior seasons for scaling and neighbors. The primary KNN uses 15 standardized weather neighbors with inverse RMS distance weights capped at 10. Average the same distance-assisted training target as the live scorer. Leave each reference day out of its own neighbor search to estimate the alert threshold at the upper training quartile. The live fit uses in-sample training scores for its threshold. Compare also the ten highest ranked recorded dates per season with chronological ties.

| Method | Hits over 100 km / 15 | Known false | Unknown flags / 72 | Hits in 40 picks |
|---|---:|---:|---:|---:|
| Calendar | 5 | 36 | 13 | 7 |
| HRRR live | 7 | 25 | 6 | 9 |
| HRRR KNN | 5 | 31 | 16 | 5 |
| HRRR fit with speed and lapse only | 7 | 25 | 4 | 9 |
| HRRR fit with lapse evolution | 7 | 22 | 6 | 9 |
| GFS live | 8 | 26 | 16 | 10 |
| GFS KNN | 3 | 23 | 21 | 5 |
| GFS smaller KNN | 6 | 24 | 14 | 6 |
| GFS smaller fit | 10 | 19 | 7 | 11 |

Equal and inverse weights with 10, 15 and 20 current-vector neighbors reached at most six HRRR and five GFS hits in 40 picks. Ranking by neighbor upper decile alone caught five and three. Weighted median distance errors averaged 24.4 and 24.0 km. Empirical upper decile coverage was 87% and 90%. Neighbor spread describes recorded outcomes, not uncertainty about a pilot's physical limit. Paired event-week bootstrap intervals for KNN minus live recall at equal budgets span −50 to −7 percentage points for HRRR and −60 to 0 for GFS.

The smaller GFS fit keeps cyclic month terms, 850 hPa speed, 900 minus 850 hPa temperature and three-hour 500 hPa cooling. It drops both signed wind components and vertical wind change. Its sole extra top-ten hit was in the season ending 2025. Without December 6 threshold hits were 9/14 versus 7/14 live. The full 10/15 Wilson 95% interval is 42–85%. Paired gain spans 0 to 29 percentage points at threshold and 0 to 21 at equal budget. Those intervals condition on fixed fits and omit multiple comparisons. Adding corridor winds reduced live-fit equal-budget hits to seven for each model. The executable includes individual omissions, stability changes, pressure gradient, seasonal coordinates and corridor comparisons.

These results cover morning HRRR and three-day GFS only. Additional leads need separate validation. No calibrated probabilities.
