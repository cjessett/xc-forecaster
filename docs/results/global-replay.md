# Global forecast comparison

[Actions](https://github.com/cjessett/xc-forecaster/actions/workflows/global-replay.yml) runs the six model/lead pairs once on workflow merge or by manual dispatch. Read GLOBAL lines and summary.json from the wind artifacts. Check retrieved counts even on green runs. Twelve consecutive unavailable dates stop that batch to bound traffic. Source details and attribution are in [GFS](../gfs.md) and [IFS](../ifs.md).

Use the R3 Ridgecast snapshot and run with Python 3.12, substituting GFS or IFS and 3, 5 or 7.

```sh
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.global_replay GFS 3 inputs/flights wind
```

Use the 00 UTC initialization on the UTC date three, five or seven days earlier and require availability by 08 Pacific on that issue date. Target 18 UTC (10 PST or 11 PDT). Leads are 90, 138 and 186 hours. This targets shared available steps and differs from the HRRR 11 local replay. The only shared predictors here are 850 hPa wind components and speed in m/s. No fabricated 25 hPa levels or analysis substitutes.

Start July 2021 on pinned recorded triangle days. For each season ending 2024 through partial 2027 count strict over-100 km events among the ten highest-ranked dates. Compare lightest wind, calendar and calendar plus wind using separate fits per model and lead. Require 40 training dates and five examples per class for fitted rankings. All training precedes the season. Equal scores break by date. This conditional comparison cannot establish the probability of a record, all-day precision, or superiority of one source when dates differ. Compare models only after intersecting coverage. Missing IFS history should stay unavailable.

The December 3 2026 GFS 00 UTC cycle verified a 90-hour field for December 6 at 18 UTC with u −1.787 and v +1.437 m/s. A second GFS spot check passed for March 8 2025. IFS AWS index reads returned HTTP 503 locally. Do not infer historical availability from a current rolling feed.
