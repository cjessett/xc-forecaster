# XC Forecaster

Which Santa Barbara days offer exceptional cross-country paragliding potential? How early have pilots made productive launches in similar weather? Compare triangle and free-distance opportunities from the morning of flight to seven days ahead.

**Planning stage.** No trained model, running pipeline or published forecast yet. The first release is a historical analysis. An operational forecast must earn its place through out-of-season testing.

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
