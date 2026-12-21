# R3-members • Individual GEFS wind forecasts

Use the [watch](watch.md) protocol, both original cutoffs and 30 NOAA GEFS perturbed members. At 850 hPa use the fractions at or below 3 m/s and at or above 6 m/s together as additions to smaller GFS. These are fixed weather thresholds, neither pilot limits nor probabilities of successful flights. Compare fixed and earlier-season thresholds. Require all 30 contemporaneous members and compare only matched dates. Record excluded dates separately. The coarse 0.5° grid cannot resolve launch winds.

- [x] Bound collection to 268 day-three and 207 day-two cases. Six workers, one date at a time, 105 minute limit and no schedule.
- [ ] Compare alerts against baseline, check coverage, repeat without December 6 and report limitations.
