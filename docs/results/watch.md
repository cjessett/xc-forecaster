# R3-watch • Early triangle alerts

- [x] Reuse the [agreement comparison](agreement.md), strict recorded Santa Barbara triangles over 100 km and 08 Pacific decision cutoffs.
- [x] Diagnose the three events missed by both smaller GFS day-three and day-two scores.
- [x] Test earlier-season threshold selection without using the evaluation season.
- [x] Compare GEFS mean and dispersion and check historical ECMWF ENS coverage.
- [x] Document results, uncertainty and remaining limitations.

## Fixed analysis plan

Use the earlier reference seasons as in [leads](leads.md). For each target, flag if either day three or day two reaches its training upper quartile. As a sensitivity check vary both cutoffs together from the 65th to 90th training percentiles in five-point steps. Choose using only previous test seasons with at least 40 recorded dates and five events, otherwise keep 75. Require fewer than one known false alert per four known negatives in that history. Maximize hits then minimize known false alerts then prefer the higher threshold. If no candidate qualifies use 90. Unknown outcomes never choose a threshold. Count their alerts separately.

For the misses compare one predictor at a time with its earlier training median. Test the month terms by averaging predictions over all twelve months, holding weather constant. Measure score shifts without changing the training fit. These are model diagnostics, not weather observations or explanations of pilot performance.

For GEFS use 00Z f090 and f066 for 18Z on the target date. Require index and field timestamps from issue to cutoff. Use NOAA 0.5° GEFS 30-member summary products at 850 hPa. Compare adding magnitude of the ensemble mean wind vector (m/s), combined component spread (root sum of squared standard deviations, m/s) and temperature standard deviation (K) to the smaller GFS fit. Compare mean alone, spreads alone and all three. These are summary fields, not member votes. Train on the same day-three reference dates for both leads. Retain the fixed threshold for ensemble tests. Repeat without Dec 6.

Probe 12 evenly spaced day-three ECMWF ENS indexes for time-valid 850 hPa u, v and temperature across members. An index alone cannot verify field availability. Stop before member collection if historical support is inadequate. Use no analysis substitutes, live changes or probabilities.

## Decision • December 20, 2026

Freeze the adaptive smaller GFS rule as the candidate for a prospective watch. Do not promote it yet. It kept the original 12 hits and reduced known false alerts from 31 to 26. Adding all GEFS summaries recovered one more event but gave 40 known false alerts. No rule tested here reached 13 with fewer than 30.

### Miss audit

Ranks below give the percentage of earlier training scores at or below each forecast score. Each row represents one miss, ordered chronologically. Only aggregate model diagnostics are shown. The re-scoring exercise changes one input while keeping all other inputs fixed, including the fitted coefficients.

| Miss | Day 3 rank | Day 2 rank | Largest upward change on either day | GEFS joint recovery |
|---|---:|---:|---|---|
| A | 60.7 | 52.5 | Median 500 hPa cooling raises day 2 to 88.5 | Yes |
| B | 3.0 | 28.0 | Median 850 hPa speed raises day 3 to 21.0 | No |
| C | 18.8 | 23.6 | Averaging over months raises day 2 to 45.1 | No |

Only A crossed the original threshold in any single-input substitution. On B the day-three wind forecast was 6.38 m/s and fell to 1.67 m/s in the day-two update. Even that update remained far below the cutoff. On C calendar effects hurt the score despite light wind. These are distinct model failure modes. They cannot establish the actual weather at launch.

### Seasonal threshold comparison

Use 61, 100, 144 and 175 earlier recorded training days for the four July–June folds ending 2024–27 (last partial). Evaluation covers 15 events, 120 known negatives and 72 sampled unknown dates. The historical [calendar comparator](leads.md) caught 5 with 36 known false and 13 unknown alerts. Smaller GFS at day three alone caught 10 with 19 and 7.

| Training percentile cutoff | Hits /15 | Known false | Unknown flags | Hits without Dec 6 /14 |
|---|---:|---:|---:|---:|
| 65 | 12 | 38 | 15 | 11 |
| 70 | 12 | 36 | 14 | 11 |
| 75 baseline | 12 | 31 | 14 | 11 |
| 80 | 12 | 28 | 11 | 11 |
| 85 | 11 | 23 | 10 | 10 |
| 90 | 8 | 18 | 9 | 7 |
| Earlier seasons only | 12 | 26 | 11 | 11 |

The adaptive thresholds were 75, 75, 90 and 85. The first two used the fallback because there were too few earlier evaluation cases. Known false alerts by season changed from 9, 14, 5, 3 to 9, 14, 1, 2. Recall was 80% (Wilson 95% interval 55–93%). The same twelve events were caught. Paired resampling of 76 negative weeks puts the change in false alert rate among known negatives at −4.2 percentage points (95% interval −8.2 to −0.9). This is conditional on fixed predictions. It excludes uncertainty from fitting, threshold selection and repeated research on these seasons. The unknown sample does not measure full-calendar alert burden.

### Ensemble coverage and results

[Collection 50701495766](https://github.com/cjessett/xc-forecaster/actions/runs/50701495766) reported failure under its strict completeness check. The [retained archive](https://github.com/cjessett/xc-forecaster/actions/runs/50701495766/artifacts/17396194649) contains 268/268 day-three and 206/207 day-two GEFS forecasts. For April 18, 2024, the two day-two indexes were dated April 17 at 16:01 UTC, after the April 16 15:00 UTC cutoff. This does not prove the forecast was originally late. Exclude that unknown date from every matched method. Reject any other gap. All 135 recorded test dates remain.

| Smaller GFS watch plus | Hits /15 | Known false | Unknown flags /71 | Hits without Dec 6 /14 |
|---|---:|---:|---:|---:|
| No GEFS, fixed 75 | 12 | 31 | 14 | 11 |
| Mean wind | 10 | 23 | 10 | 9 |
| Wind and temperature spreads | 11 | 44 | 17 | 10 |
| Mean wind and spreads | 13 | 40 | 17 | 12 |
| No GEFS, adaptive | 12 | 26 | 11 | 11 |
| Mean wind, adaptive | 10 | 23 | 10 | 9 |
| Spreads, adaptive | 9 | 37 | 14 | 9 |
| Mean wind and spreads, adaptive | 10 | 33 | 13 | 9 |

The fixed joint fit had 87% recall (Wilson 95% interval 62–96%). The paired improvement over fixed smaller GFS spans 0 to +21 percentage points across 14 event weeks. The known false alert rate rose by 7.5 points (paired interval +0.7 to +14.8). The adaptive ensemble rows are post hoc checks of the same earlier-season rule. The full ensemble fit selected 75, 75, 90 and 90. Do not interpret the 0.5° nearest grid cell, about 19 km from the anchor, as a local ridge observation.

The [ECMWF ENS direct output](https://confluence.ecmwf.int/pages/viewpage.action?pageId=663003981) index probes returned eight HTTP 503 and four HTTP 404 responses on the AWS mirror. No usable historical ENS sample was established. This is an access limitation and says nothing about forecast quality.

## Reproduction and follow-up

Use the same [lead archive and repair](leads.md#reproduction) as the agreement comparison. Extract the GEFS artifact into /tmp/ens. Its SHA-256 is cbe7bf058e47f2ede397b03e99e697f317c23a797567db618550723a0cfd05f5. No new collection is required for this report.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --offline --locked python -m xc.verification.watch /tmp/cal /tmp/syn /tmp/windows /tmp/leads
PYTHONPATH=src uv run --offline --locked python -m xc.verification.watch /tmp/cal /tmp/syn /tmp/windows /tmp/leads /tmp/ens
```

- [ ] Test the frozen watch on fresh seasons. Preserve the cutoff selection rule and known false budget. Withhold probabilities.
- [ ] Revisit ECMWF ENS only when a historical source with defensible issue-time availability is accessible. GEFS member-by-member voting remains untested.
