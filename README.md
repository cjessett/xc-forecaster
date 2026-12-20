# XC Forecaster

Which Santa Barbara days offer exceptional cross-country paragliding potential? How early have pilots made productive launches in similar weather? Compare triangle and free-distance opportunities from the morning of flight to seven days ahead.

**[Historical dashboard](https://cjessett.github.io/xc-forecaster/#2026-12-06)** · [Operations](docs/operations.md) · [Validation gates](docs/scorecard.md)

The frozen historical release compares recorded Santa Barbara flights and HRRR weather on 2,214 dates through December 12, 2026. Experimental route estimates describe a pilot at the 90th percentile of prior ability. Actual longest flights can differ substantially. Threshold probabilities, launch onset and continuous soaring windows remain unavailable. No operational forecast has passed as-issued evaluation.

Start with the [analog example](docs/results/N1.md), [distance validation](docs/results/D1.md), [threshold support](docs/results/D2.md), [launch timing](docs/results/L1.md) and [forecast replay](docs/replay.md).

## Start here

- [Pick a small task](docs/tasks.md) and follow [contribution rules](AGENTS.md).
- [Metric definitions](docs/metrics.md) explain the estimates, uncertainty and what the archive cannot tell us.
- [Data contracts](docs/contracts.md) define the boundaries between independent workstreams.

For a fresh agent, send just this prompt with the ID filled in.

> Implement only task F1 in cjessett/xc-forecaster. Read AGENTS.md, the task index and the linked task section. Claim the branch, use synthetic fixtures, run the focused checks and open a PR with a short handoff. Leave unrelated work untouched.

## Delivery milestones

1. **Reproduce a day.** Join archived Santa Barbara flights to hourly weather for December 6, 2026 and comparison dates. Verify the reported ~144 km triangle against the archive. Never hard-code the result or use it as a training label for launch onset.
2. **Explain exceptional days.** Compare historical analogs, distance distributions, launch timing and route types. Keep disappointing matches visible.
3. **Test forecasts as issued.** Evaluate the same questions with archived model runs available at each decision time.
4. **Publish results.** Aim for a static GitHub Pages dashboard and incremental GitHub Actions updates with no paid infrastructure. Measure transfer, storage and runner use before scheduling.

Coverage target begins in 2016 where sources overlap. Start with EJ Bowl, Skyport and VOR launches. Weather sampling extends east along the range toward Fillmore. [Ridgecast](https://github.com/cjessett/ridgecast) supplies flights. [Isobar](https://cjessett.github.io/historic-weather/) provides weather maps for reviewing analogs. This project runs separately from both.

## Local tests

Use Python 3.12. From the repository root run the following commands.

```sh
python -m pip install uv==0.13.15
uv sync --locked
uv run --offline --locked pytest -q
```

The first two commands fetch dependencies. Tests use local synthetic inputs and DuckDB's built-in Parquet support. To run one assignment, append its file path, for example `tests/test_F1.py`. For scripts outside pytest, set `PYTHONPATH=src`.

[Schema v1](src/xc/schemas/v1.py) checks top-level column names and normalized weather units. It allows additional feature columns. Producers remain responsible for value types, nullability, quality checks and nested forecast validation. Keep private inputs under ignored `data/` and generated files under `artifacts/`.
