# Historical dashboard operations

[Site](https://cjessett.github.io/xc-forecaster/#2026-12-06) · [Build history](https://github.com/cjessett/xc-forecaster/actions/workflows/publish.yml)

GitHub Pages must use GitHub Actions. The Historical dashboard workflow runs a build without deployment on pull requests, Monday checks and manual dispatch by default. Main pushes affecting source, workflow, config or web publish automatically. Only the deployment job gets Pages and OIDC permissions. Use manual deploy on main to republish.

## Reproduce a dry run

Check out the weather and flight revisions from publish.yml under inputs/weather and inputs/flights. From a clean checkout with Python 3.12, uv and Node 24 run

```sh
uv sync --locked
uv run --offline --locked pytest -q
(cd web && npm ci && npm test)
PYTHONPATH=src uv run --offline --locked python -m xc.publish.export inputs/weather/hrrr inputs/flights output
cp output/*.json web/dist/
python -m http.server 8509 --directory web/dist
```

Visit /#2026-12-06 and change dates. For a fixture keyboard, stale-state and narrow screen check, install Playwright outside the project and run node web/smoke.cjs with NODE_PATH set to its modules and CHROME set to a Chromium executable. Run the workflow validation against every JSON before publishing.

## Updates and recovery

The December 12, 2026 snapshot is deliberately frozen. Monday checks reuse the aggregate JSON cache keyed by both source revisions, config, Python and lockfile. They do not fetch new flight observations or claim forecast freshness. Update the pins, N1 provenance and export cutoff together for a new reviewed snapshot. Expand annual inputs for dates beyond 2026. Never deploy inputs, secrets, pilot records or model binaries.

A failed build leaves the previous deployment in place. For rollback rerun the last successful main deployment while its artifact is retained (seven days), or revert the offending change on a branch and merge after checks. Verify the public date index and December 6 route values after recovery.

The local build produced 2,214 dates in roughly 18 MiB on disk. Initial load requests the shell, date list and one report. Subsequent selections load one small report. Budget target is zero paid services on the public repository. Monitor Actions duration and Pages traffic before increasing frequency. No live forecasts are scheduled. See scorecard.md for release gates and replay.md for missing sources.
