# R3-watch • Early triangle alerts

- [x] Reuse the [agreement comparison](agreement.md), strict recorded Santa Barbara triangles over 100 km and 08 Pacific decision cutoffs.
- [ ] Diagnose the three events missed by both smaller GFS day-three and day-two scores.
- [ ] Test earlier-season threshold selection without using the evaluation season.
- [ ] Compare GEFS mean and dispersion and check historical ECMWF ENS coverage.
- [ ] Document results, uncertainty and remaining limitations.

## Fixed analysis plan

Use the earlier reference seasons as in [leads](leads.md). For each target, flag if either day three or day two reaches its training upper quartile. As a sensitivity check vary both cutoffs together from the 65th to 90th training percentiles in five-point steps. Choose using only previous test seasons with at least 40 recorded dates and five events, otherwise keep 75. Require fewer than one known false alert per four known negatives in that history. Maximize hits then minimize known false alerts then prefer the higher threshold. If no candidate qualifies use 90. Unknown outcomes never choose a threshold. Count their alerts separately.

For the misses compare one predictor at a time with its earlier training median. Test the month terms by averaging predictions over all twelve months, holding weather constant. Measure score shifts without changing the training fit. These are model diagnostics, not weather observations or explanations of pilot performance.

For GEFS use 00Z f090 and f066 for 18Z on the target date. Require index and field timestamps from issue to cutoff. Use NOAA 0.5° GEFS 30-member summary products at 850 hPa. Compare adding magnitude of the ensemble mean wind vector (m/s), combined component spread (root sum of squared standard deviations, m/s) and temperature standard deviation (K) to the smaller GFS fit. Compare mean alone, spreads alone and all three. These are summary fields, not member votes. Train on the same day-three reference dates for both leads. Retain the fixed threshold for ensemble tests. Repeat without Dec 6.

Probe 12 evenly spaced day-three ECMWF ENS indexes for time-valid 850 hPa u, v and temperature across members. An index alone cannot verify field availability. Stop before member collection if historical support is inadequate. Use no analysis substitutes, live changes or probabilities.
