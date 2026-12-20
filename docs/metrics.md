# Metric definitions and release criteria

All choices below are starting hypotheses. Version changes and evaluate them on later seasons. Report the denominator next to every result. The archive contains uploaded flights, with unknown coverage of failed launches and unflown days.

## Potential and strategy

- **Exceptional pilot** means a pilot at the 90th percentile of prior route-specific ability. Estimate pilot effects with shrinkage for sparse histories. Compare against a simple historical ranking. Hold ability fixed across forecasts. A high-performing pilot and an unusually good outcome are different quantities.
- **Triangle potential** is the conditional median km for this pilot among uploaded triangles in comparable conditions. Display the central 80% prediction interval (P10–P90) for one outcome. It describes variability, not the physical ceiling. Start with a fixed reference launch policy drawn from training data so participation or actual launch time cannot leak into the daily estimate.
- **P(>100 km), P(>130 km)** refer to one such recorded flight per route. Fit a coherent conditional distribution or dense monotone quantiles. Do not extrapolate from three quantiles or equate this with the chance someone breaks a record. Require ordered probabilities. Show event counts by independent day. With only a few historical 130 km days, withhold a numerical probability until calibration is defensible.
- **XC percentile** ranks the predicted triangle median against comparable historical predictions from the same horizon and reference population. Use past out-of-sample scores. A 98th percentile day outranks about 98% of reference days. It does not imply a 98% chance of success.
- **Atmospheric percentile** ranks a separately defined weather-only favorability score over all covered weather days, including those lacking flights. Start with equal-weight percentile ranks of daytime convective depth, incoming solar energy, low shear and weak along-range wind magnitude for triangles. Test signs, redundancy and seasonal sensitivity. Report both seasonal and full-period ranks. Never present rarity alone as favorability.
- **Preferred route** compares each route's predicted median relative to its own historical distribution. Also expose absolute km. Return unclear when support is poor or the difference is unstable under day resampling. Scored geometry cannot reveal intended route. Route selection bias prevents a causal claim.
- **Analogs** rank all earlier days by standardized weather distance. Then filter a second list to exceptional outcomes (initially triangle ≥100 km). Show missing outcomes and poor matches. Keep the event being predicted out of its own comparison set. Similarity is not probability.

## Morning and soaring window

1. Estimate P(distance ≥20 km | recorded launch in bin, weather, site, prior ability). Include all recorded flight types. Check 10 and 50 km sensitivity. Use elapsed duration only if independently supported by archive field definitions. Report flight and independent-day counts by bin. Account for sunrise, weekday, pilot timing habits and repeated pilots.
2. Show local 15-minute bins as a reporting grid. Hourly weather interpolation adds no independent evidence. Suppress unsupported bins. Validate against later recorded launches. A long flight after an early launch may include waiting for lift.
3. **Probability usable soaring has begun** is a latent cumulative probability, distinct from launch success. First successful launch is an imperfect proxy. The archive cannot identify true onset without assumptions. First model time to first recorded productive launch, accounting for pilot arrival and reporting. Use risk sets only with defensible coverage. Test sensitivity to delayed arrival and omitted failed flights. Never treat a quiet morning as proof of no lift or a short flight as proof of failure.
4. Only expose p_onset_by as an explicitly experimental monotone curve if assumptions and support justify it. Otherwise return null and show the observed proxy separately. Report 25/50/75/90% crossing times only when reached within support. No manual reports, even for Dec 6.
5. **Estimated soaring window** is an atmospheric proxy. Compare hourly heating, mixing above terrain, ridge wind and shear against successful launches. Estimate the contiguous supported interval with a versioned rule. Last takeoff cannot establish the end of lift. Withhold unsupported end time and duration. Never imply these metrics establish safe flying conditions.

## Verification

Use rolling whole seasons, for example July–June named by ending year. Hold out all sites on each day together. Fit ranks, analog scaling, pilot effects and feature selection using only prior information. Keep a final season untouched during tuning. Compare with season-only and simple historical baselines.

Report top-10 day overlap on days with observed outcomes, rank correlation, quantile loss, interval coverage and width, Brier scores and reliability by support. Bootstrap by day or weather episode. Report missing coverage separately. Evaluate launch proxy calibration separately from onset assumptions. Predeclare a minimum support policy per metric before inspecting holdout results. If a metric fails its gate, publish the reason instead of a number.
