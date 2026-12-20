# Analysis workstream

Read the relevant [metric definition](metrics.md) and [contract](contracts.md). Each ID owns src/xc/analysis/<lowercase ID>.py and tests/test_ID.py. Use a named function per metric. Record experiments in docs/results/ID.md with sample size, exclusions, baseline and limitations. Start with one site and one baseline before adding complexity.

### V1

Build chronological train/test indices grouped by local day and July–June season. Assert no overlap across sites and no records available after a simulated cutoff. Test the June/July boundary and daylight saving transition.

### X1

Compute elapsed-time integrals of solar and sensible heating since sunrise, mixed-layer top MSL, 925–850 and 850–700 hPa lapse rates and inversion strength. Verify units on a hand-calculated profile and propagate missing hours. Follow [XC Skies](https://docs.xcskies.com/home/documentation/xc-skies-layers) for physical context. Treat convection velocity scale, cloud base and trigger deficit as follow-up experiments.

### X2

Project winds along and across each ridge. Compute shear, changes through the day and a route summary of adverse winds with point coverage. Test cardinal vectors, opposing return legs and a missing pass. Do not infer flown tracks.

### X3

Implement the atmospheric percentile baseline on all covered days. Compare weather variables on exceptional and ordinary recorded days using season-matched summaries and day counts. Fit scaling on prior seasons. Report whether a small additive model improves the seasonal baseline before adding interactions. Test rank stability when future data are appended.

### N1

Retrieve nearest prior dates by standardized weather distance. Return overall and exceptional lists with differences and coverage. Test self-exclusion, no exceptional match and a similar day without uploaded flights. Never use distance flown in similarity weights calculated on test dates.

### D1

Estimate P10, median and P90 km per route using regularized quantile regression with prior ability and a small feature set. Evaluate at the 90th-percentile pilot. Compare with route-only quantiles. Check order, held-out interval coverage and participation sensitivity. Preserve poor outcomes.

### D2

Derive strict exceedances at 100 and 130 km from a sufficiently resolved fitted distribution. Verify monotonicity, count unique event days and compare calibration against base rates. A sparse synthetic tail must return unavailable. No record probability by extrapolation.

### D3

Rank triangle potential and free-distance potential separately using prior out-of-sample predictions. Compare route ranks with day-block resampling. Test ties, missing routes and unstable rankings. Return unclear when warranted.

### L1

Fit a regularized logistic or additive model for productive launch given an uploaded flight. Evaluate by time since sunrise and local quarter hour with independent-day counts. Test a quiet morning, an early short flight followed by a long flight and unsupported bins. Report threshold sensitivity.

### L2

Estimate the distribution of first recorded productive launches. Compare plausible pilot arrival delays and reporting patterns. Test that shifting all arrivals later affects the observed proxy. Document whether latent onset is identifiable. Default to null for physical onset. Test cumulative monotonicity and absent crossings.

### L3

Compute a continuous daytime interval from mixed-layer growth, heating and wind profiles. Compare candidate rules against recorded productive launches on held-out days. Show sensitivity to cutoffs. Test interrupted heating and missing afternoon data. Never infer end of lift from the final launch.
