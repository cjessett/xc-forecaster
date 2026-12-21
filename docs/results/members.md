# R3-members • Individual GEFS wind forecasts

Use the [watch](watch.md) protocol, both original cutoffs and 30 NOAA GEFS perturbed members. At 850 hPa use the fractions at or below 3 m/s and at or above 6 m/s together as additions to smaller GFS. These are fixed weather thresholds, neither pilot limits nor probabilities of successful flights. Compare fixed and earlier-season thresholds. Require all 30 contemporaneous members and compare only matched dates. Record excluded dates separately. The coarse 0.5° grid cannot resolve launch winds.

- [x] Bound collection to 268 day-three and 207 day-two cases. Six workers, one date at a time, 105 minute limit and no schedule.
- [x] Compare alerts against baseline, check coverage, repeat without December 6 and report limitations.

## R3-members-results • December 20, 2026

Keep the fixed live watch. Neither member variant recovered a missed event. The earlier-season GFS threshold remains the more promising prospective candidate. It caught the same events as fixed GFS with five fewer known false alerts. Only 15 events and four evaluation seasons are available and the archive has been examined repeatedly. No probability or deployment change follows from this comparison.

[Collection run](https://github.com/cjessett/xc-forecaster/actions/runs/50712703473) returned 267 of 268 day-three and 206 of 207 day-two sets, or 14,190 validated member winds. Two unavailable members on December 8, 2026 (first error HTTP 503) excluded one known negative and its day-three reference row. Late day-two indexes on April 18, 2024 excluded one unknown. Both methods use identical remaining support. Training uses only earlier seasons with complete day-three inputs. Each lead targets 18 UTC using 00 UTC issues available by 08 Pacific on issue day.

The 205 matched days include 15 Santa Barbara recorded triangles strictly over 100 km, 119 other recorded days and 71 sampled unknowns. Unknown flags have no verified outcome. They are excluded from false alerts. Calendar on the original 207 dates caught 5 of 15 with 36 known false and 13 unknown flags. Use the matched comparisons below for incremental effects.

| GFS watch | Hits /15 | Wilson 95% recall | Known false /119 | Unknown flags /71 | Hits excluding Dec 6 /14 |
|---|---:|---:|---:|---:|---:|
| Fixed | 12 | 55–93% | 31 | 14 | 11 |
| Fixed + members | 10 | 42–85% | 26 | 10 | 9 |
| Earlier-season threshold | 12 | 55–93% | 26 | 11 | 11 |
| Earlier-season threshold + members | 8 | 30–75% | 22 | 7 | 7 |

Both adaptive fits chose training percentiles 75, 75, 90 and 85 in order. With members, the paired recall change for fixed GFS was −13 percentage points (95% weekly bootstrap −33 to 0) and the change in known false alert rate was −4 points (−11 to +3). For adaptive GFS the corresponding changes were −27 points (−47 to −7) and −3 points (−9 to +3). These intervals resample 14 event weeks and 76 negative weeks separately, 5,000 draws each. They do not account for model selection or future seasonal shifts.

## Reproduce

Use the [lead archive with repair](leads.md#reproduction) and extract the issued-members artifact to /tmp/members. SHA-256 of the ZIP is c4aa06a242775c4ca84c8ce0203fd10474a0df8c814260f39b90511b24819394. Retention is 30 days. Use cached data before considering new collection.

```sh
PYTHONPATH=src uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.members /tmp/cal /tmp/syn /tmp/windows /tmp/leads /tmp/members
```

The synthetic constant-feature regression reproduces both baselines. Keep testing the frozen rule on new seasons as they become available.
