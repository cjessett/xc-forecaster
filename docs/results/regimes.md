# R3-regimes • Weather patterns and nonlinear response

- [x] Freeze the comparison before scoring. Use the [lead replay](leads.md) without additional collection.
- [x] Check the weather groups and compare both alternatives to calendar and original models.
- [x] Review misses recovered and lost, fixed-budget rankings and sensitivity without December 6.
- [x] Record the decision and any remaining validation.

The primary tests are HRRR morning and GFS day three. The other 16 offsets check transfer. Keep the HRRR reference and smaller GFS candidate as the respective parents. Include deployed GFS too. Fit two separate extensions with the same seasonal terms and regularization as before.

1. Split wind speed and instability at their earlier recorded training medians. Add four group indicators to allow different scores for each combination. Below-median speed is the lighter wind group. At or above median instability is the steeper temperature drop group.
2. Add positive deviations above each median and the product of the two signed median-centered predictors. This lets slopes change across the medians and lets the effect of wind vary with instability.

HRRR uses 5,000 ft wind (m/s) and 4,000–5,000 ft lapse rate (°C/km). GFS uses 850 hPa speed (m/s) and 900 minus 850 hPa temperature (K). The groups are relative to each training fold, not fixed physical thresholds. Do not choose splits from exceptional dates.

Use the same prior July–June seasons, training upper quartile and ten retrospective picks per test season. Keep 72 unknowns separate. Compare hits on recorded Santa Barbara triangles strictly over 100 km, known false alerts, unknown alerts and paired changes. Reuse existing 08 Pacific cutoffs. Withhold probabilities. The same historical cases informed past research, so any gain needs independent replication.

## Decision • December 20, 2026

Keep live scoring unchanged. Neither primary comparison improved threshold recall. The two-day GFS slope interaction is worth checking prospectively, with extra alert burden counted. No version met 13 of 15 hits with fewer than 30 known false alerts.

Every offset has 135 recorded days (15 events and 120 others), plus 72 sampled unknowns. Calendar alone caught 5 with 36 known false and 13 unknown flags. Its equal-budget ranking caught 7 in 40 picks. Results in each cell below are **hits / known false / unknown flags / hits in 40 picks**. Parent is deployed HRRR or smaller GFS. Deployed GFS uses additional wind components and vertical wind change.

| Source and days ahead | Deployed | Parent | Groups | Changing slopes |
|---|---|---|---|---|
| HRRR 0 | 7 / 25 / 6 / 9 | 7 / 25 / 6 / 9 | 7 / 25 / 8 / 8 | 7 / 27 / 11 / 8 |
| HRRR 1 | 9 / 33 / 9 / 8 | 9 / 33 / 9 / 8 | 8 / 32 / 12 / 7 | 9 / 36 / 16 / 7 |
| GFS 0 | 6 / 27 / 16 / 8 | 5 / 20 / 5 / 10 | 7 / 24 / 9 / 9 | 7 / 23 / 11 / 10 |
| GFS 1 | 4 / 26 / 16 / 7 | 6 / 20 / 10 / 8 | 7 / 24 / 14 / 5 | 8 / 27 / 16 / 9 |
| GFS 2 | 6 / 23 / 19 / 8 | 10 / 24 / 11 / 8 | 10 / 27 / 12 / 11 | 11 / 29 / 14 / 10 |
| GFS 3 | 8 / 26 / 16 / 10 | 10 / 19 / 7 / 11 | 8 / 20 / 11 / 11 | 10 / 23 / 10 / 10 |
| GFS 4 | 5 / 24 / 15 / 5 | 3 / 18 / 6 / 7 | 6 / 27 / 10 / 8 | 5 / 18 / 7 / 7 |
| GFS 5 | 8 / 26 / 15 / 9 | 6 / 18 / 7 / 9 | 8 / 19 / 9 / 9 | 7 / 25 / 10 / 9 |
| GFS 6 | 8 / 31 / 19 / 8 | 3 / 25 / 7 / 8 | 5 / 23 / 12 / 6 | 7 / 30 / 9 / 8 |
| GFS 7 | 2 / 29 / 16 / 4 | 2 / 15 / 12 / 5 | 2 / 18 / 16 / 4 | 5 / 20 / 15 / 6 |
| GFS 8 | 5 / 27 / 14 / 8 | 5 / 25 / 9 / 6 | 4 / 24 / 8 / 6 | 7 / 26 / 12 / 8 |
| GFS 9 | 5 / 31 / 10 / 6 | 3 / 19 / 5 / 5 | 3 / 17 / 10 / 5 | 3 / 22 / 8 / 6 |
| GFS 10 | 5 / 24 / 12 / 6 | 3 / 17 / 8 / 5 | 2 / 19 / 12 / 7 | 6 / 22 / 13 / 7 |
| GFS 11 | 6 / 21 / 12 / 8 | 3 / 12 / 9 / 9 | 4 / 16 / 10 / 8 | 4 / 23 / 10 / 7 |
| GFS 12 | 3 / 25 / 16 / 5 | 0 / 21 / 10 / 4 | 5 / 18 / 15 / 8 | 3 / 30 / 10 / 5 |
| GFS 13 | 5 / 20 / 15 / 7 | 4 / 23 / 11 / 6 | 4 / 24 / 9 / 7 | 2 / 24 / 13 / 5 |
| GFS 14 | 4 / 20 / 15 / 6 | 4 / 13 / 5 / 8 | 5 / 16 / 7 / 7 | 4 / 28 / 11 / 5 |
| GFS 15 | 4 / 28 / 11 / 5 | 5 / 16 / 9 / 7 | 3 / 16 / 13 / 5 | 6 / 24 / 13 / 6 |

### What changed

- Morning HRRR retained 7/15 hits (Wilson 95% interval 25–70%) with both extensions. Each gained one event and lost one in the same week. The resulting paired week interval collapses to zero and does not establish equivalence.
- Day-three GFS groups recovered one and lost three compared with smaller GFS. Changing slopes gained one and lost one while increasing known false alerts from 19 to 23. Paired 95% recall differences span −40 to +13 and −19 to +20 percentage points respectively.
- Day-two GFS changing slopes recovered one and lost none versus smaller GFS, reaching 11/15 (73%, Wilson 95% interval 48–89%). The paired gain spans 0 to +21 percentage points across 14 event weeks. Known false alerts increased by five and unknown flags by three. Removing December 6 gives 10/14 versus 9/14. At equal budget groups captured 11 versus 10 for changing slopes and 8 for the parent.
- The single additional day-two threshold hit was in the season ending 2024. Hits by season were 1, 4, 3, 3 versus 0, 4, 3, 3. The bootstrap conditions on fixed scores and excludes model and lead selection. The gain has not repeated across seasons.

### Weather patterns

Entries count events over recorded days within each group. The median splits vary with the training fold. The higher wind group can still mean light wind. For two-day GFS the dividing speed ranged from 2.00 to 2.15 m/s, with temperature differences of 2.74–2.83 K.

| Wind and temperature drop | Morning HRRR | GFS day 2 | GFS day 3 |
|---|---:|---:|---:|
| Lower, steeper | 3/37 | 4/32 | 4/30 |
| Lower, shallower | 6/37 | 2/36 | 1/32 |
| Higher, steeper | 5/35 | 9/37 | 6/38 |
| Higher, shallower | 1/26 | 0/30 | 4/35 |

The higher wind and steeper drop group contained two-day GFS events in every season (1/11, 3/12, 3/9, 2/5). The concentration weakened at three days. The same 15 outcomes recur across offsets, and the HRRR and GFS predictors cover different layers. These counts cannot establish a wind limit or an event probability.

## Reproduce

Use the [lead inputs and recovered forecast](leads.md#reproduction). No new weather collection or flight downloads. Place the recovered file in /tmp/leads/GFS-14. Only the pinned Ridgecast aggregate reference supplies outcomes.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.regimes /tmp/cal /tmp/syn /tmp/windows /tmp/leads
```

- [ ] Prospective check on a fresh season when available. Freeze both two-day comparisons before viewing new outcomes. Report the extra alerts alongside recall and avoid picking an offset after seeing results.
