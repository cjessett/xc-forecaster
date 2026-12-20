# R3-agreement • Successive forecasts for Santa Barbara

- [x] Fix rules before looking at joint outcomes. Reuse the [issued lead archive](leads.md#reproduction), including its single repair, with no new collection.
- [x] Compare forecast persistence and revision against the latest single forecast.
- [x] Measure confirmation and missed events when HRRR becomes available.
- [x] Check uncertainty, record-day sensitivity and fixed-budget rankings before deciding.

Primary decisions are 08 Pacific three and two days out, the day before and the morning of the target. For each decision D, the latest smaller GFS forecast is D and the two earlier daily 00Z forecasts are D+1 and D+2 for the same target. Compare the median of three (majority vote), arithmetic mean and a recency-weighted mean with weights 3, 2, 1. The deployed full GFS and calendar scores are controls. Report other three-run decisions through D13 separately. D14 and D15 have insufficient earlier runs within the archive.

For D1 and D0 also compare the corresponding HRRR forecast against the two earlier GFS forecasts from D3 and D2. Require both GFS forecasts to flag plus HRRR for strict confirmation. Compare two of three and the mean. At D0 also compare the mean of the two HRRR issues. Keep the models' original valid times and availability cutoffs. No later forecast can enter an earlier decision.

Train on earlier July–June seasons using the original reference fits, without pooling model weather or retraining at each offset. Express each score as its inclusive rank count among training scores minus the count needed to reach the upper quartile. A nonnegative margin reproduces the original alert including ties. All components of a combination have the same training count. Single-model rankings use continuous scores. Combined rankings break tied margins by earlier date. Compare hits, known false alerts, unknown flags and hits among ten recorded picks per season. Repeat without Dec 6. Use Ridgecast archive aggregates only. No probabilities or live score changes.

## Decision • December 20, 2026

Keep live guidance unchanged. A morning two-of-three vote reduced known false alerts from 25 to 16 relative to HRRR and recovered four events while losing one. It caught exactly the same ten exceptional dates as the earlier smaller GFS day-three fit, with three fewer known false alerts and two fewer unknown flags. The votes used on the day before and morning both retained those same ten events. Requiring unanimity missed eleven events.

The four rolling folds have 61, 100, 144 and 175 earlier recorded training dates. Each decision tests 135 recorded days, including 15 strictly over 100 km, plus 72 sampled unknowns. The ten picks per season are a retrospective budget. Unknown flags are not full-calendar false alarms.

### HRRR confirmation

The GFS inputs below are always the smaller fit at three and two days out. Either and both GFS alerts are post hoc diagnostics available as early as day two. Their ranking scores are the maximum and minimum margins. Calendar alone captured 5 with 36 known false and 13 unknown flags.

| Decision | Rule | Hits /15 | Known false | Unknown | Hits in 40 picks | Hits without Dec 6 /14 |
|---|---|---:|---:|---:|---:|---:|
| 3 days ahead | GFS | 10 | 19 | 7 | 11 | 9 |
| 2 days ahead | GFS | 10 | 24 | 11 | 8 | 9 |
| 2 days ahead | Either GFS | 12 | 31 | 14 | 10 | 11 |
| 2 days ahead | Both GFS | 8 | 12 | 4 | 11 | 7 |
| 1 day ahead | HRRR | 9 | 33 | 9 | 8 | 8 |
| 1 day ahead | Two of three | 10 | 21 | 7 | 11 | 9 |
| 1 day ahead | All three | 5 | 9 | 2 | 10 | 4 |
| 1 day ahead | Mean | 8 | 17 | 6 | 12 | 7 |
| Morning | HRRR | 7 | 25 | 6 | 9 | 6 |
| Morning | Two of three | 10 | 16 | 5 | 11 | 9 |
| Morning | All three | 4 | 5 | 1 | 10 | 3 |
| Morning | Mean | 8 | 14 | 4 | 10 | 7 |
| Morning | Two HRRR mean | 7 | 27 | 9 | 8 | 6 |

The morning vote caught 2, 3, 3 and 2 events by season versus HRRR's 3, 1, 2 and 1. Its Wilson 95% recall interval is 42–85%. A paired resample of the 14 event weeks gives a recall difference versus morning HRRR of +20 percentage points (95% interval −7 to +47). The corresponding day-before difference is +7 points (−21 to +33). Identical hits versus day-three GFS give a degenerate interval on this sample. Neither that nor the bootstrap accounts for model selection or future seasons.

### What changed from day three to day two

| Smaller GFS alert sequence | Events | Other recorded | Unknown |
|---|---:|---:|---:|
| Stayed on | 8 | 12 | 4 |
| Turned off | 2 | 7 | 3 |
| Turned on | 2 | 12 | 7 |
| Stayed off | 3 | 89 | 58 |

The day-two update gained two events and lost two. Of the eight persistently flagged events, only four also triggered HRRR on the morning. Either GFS captured 12/15 (Wilson 95% interval 55–93%) with 31 known false alerts. That misses both parts of the 13-hit, fewer-than-30 goal. Treat these counts as exploratory.

### Successive GFS runs

Each cell shows hits / known false alerts / unknown flags / hits in 40 picks. Latest refers to smaller GFS. The three-run rules use only that fit. Deployed is the existing full GFS fit.

| Days ahead | Deployed | Latest | Vote | Mean | Recency weighted |
|---:|---|---|---|---|---|
| 0 | 6 / 27 / 16 / 8 | 5 / 20 / 5 / 10 | 7 / 19 / 8 / 9 | 7 / 16 / 8 / 10 | 6 / 17 / 8 / 10 |
| 1 | 4 / 26 / 16 / 7 | 6 / 20 / 10 / 8 | 10 / 18 / 8 / 10 | 9 / 15 / 8 / 11 | 7 / 16 / 8 / 10 |
| 2 | 6 / 23 / 19 / 8 | 10 / 24 / 11 / 8 | 9 / 17 / 7 / 11 | 7 / 15 / 3 / 11 | 9 / 17 / 6 / 10 |
| 3 | 8 / 26 / 16 / 10 | 10 / 19 / 7 / 11 | 8 / 12 / 3 / 10 | 7 / 9 / 3 / 9 | 7 / 12 / 3 / 10 |
| 4 | 5 / 24 / 15 / 5 | 3 / 18 / 6 / 7 | 3 / 15 / 4 / 10 | 2 / 12 / 3 / 7 | 2 / 9 / 2 / 9 |
| 5 | 8 / 26 / 15 / 9 | 6 / 18 / 7 / 9 | 3 / 12 / 5 / 9 | 3 / 11 / 3 / 8 | 4 / 14 / 3 / 8 |
| 6 | 8 / 31 / 19 / 8 | 3 / 25 / 7 / 8 | 3 / 13 / 6 / 8 | 2 / 12 / 3 / 8 | 3 / 14 / 3 / 7 |
| 7 | 2 / 29 / 16 / 4 | 2 / 15 / 12 / 5 | 3 / 12 / 6 / 5 | 1 / 7 / 4 / 4 | 1 / 7 / 4 / 5 |
| 8 | 5 / 27 / 14 / 8 | 5 / 25 / 9 / 6 | 4 / 13 / 6 / 6 | 2 / 4 / 3 / 6 | 2 / 6 / 4 / 5 |
| 9 | 5 / 31 / 10 / 6 | 3 / 19 / 5 / 5 | 2 / 6 / 3 / 7 | 0 / 3 / 1 / 8 | 1 / 5 / 3 / 6 |
| 10 | 5 / 24 / 12 / 6 | 3 / 17 / 8 / 5 | 1 / 10 / 3 / 5 | 1 / 3 / 2 / 7 | 1 / 4 / 1 / 8 |
| 11 | 6 / 21 / 12 / 8 | 3 / 12 / 9 / 9 | 0 / 11 / 9 / 6 | 1 / 7 / 4 / 5 | 1 / 7 / 5 / 5 |
| 12 | 3 / 25 / 16 / 5 | 0 / 21 / 10 / 4 | 1 / 10 / 6 / 5 | 0 / 5 / 3 / 4 | 0 / 9 / 4 / 3 |
| 13 | 5 / 20 / 15 / 7 | 4 / 23 / 11 / 6 | 4 / 9 / 6 / 9 | 3 / 4 / 2 / 8 | 4 / 7 / 4 / 6 |

At day one the vote improved from six to ten events versus latest smaller GFS, with two fewer known false and two fewer unknown alerts. At day three it lost two hits while reducing known false alerts by seven. The same target days recur at every offset. Do not pool them or choose a different method for each lead from this comparison.

### Reproduction

Extract the [lead inputs](leads.md#reproduction) into the corresponding folders below. Include the recovered forecast in /tmp/leads/GFS-14. All combinations fail closed on missing dates. Reports are aggregates only.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.agreement /tmp/cal /tmp/syn /tmp/windows /tmp/leads
```

- [ ] Check the morning vote against both the day-three smaller fit and morning HRRR on a fresh season. Count newly caught and lost events explicitly before promotion.
