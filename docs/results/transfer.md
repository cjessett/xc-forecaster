# Forecast training comparison

[Actions](https://github.com/cjessett/xc-forecaster/actions/workflows/transfer.yml) reuses the existing morning profile cache. Run only once on merge or manually. The training-comparison artifact contains transfer.json, the profile inputs and missing dates. Inspect TRANSFER log lines for the four seasonal folds.

Use the pinned weather and flight inputs and extract the morning-replay artifact into replay/ to avoid duplicate downloads.

```sh
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.verification.transfer inputs/weather/hrrr inputs/flights replay
```

The frozen comparison requests 421 profiles including the original 135 test dates. Before checking flight outcomes, sample one date per ten complete dates with a fixed seed and drop the incomplete last group. Of 221 sampled dates, 125 are in evaluation seasons and 115 of these lack recorded triangles. Use those dates for estimating flag frequency only. Report missing forecast coverage separately.

Train each model on identical earlier recorded triangle days with available issues. Compare calendar, later HRRR analysis predictors and issued forecast predictors. Score every test case with issued fields. Compute each 90th percentile threshold on that model's earlier sampled forecast dates, then measure recall, recorded false alerts and flag burden. The baseline therefore has a different reference set from the full-history morning audit. Compare within this experiment. Compare the ten best ranked recorded days in each season at equal budgets. Keep ties in chronological order. The last fold is partial. Exclude December 6 in sensitivity. Never infer physical potential from the absence of flight uploads. Do not report a calibrated probability from this experiment.
