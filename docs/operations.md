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

## P2-live · Experimental triangle outlook

The default [forecast](https://cjessett.github.io/xc-forecaster/) loads outlook.json separately from the archive. Archive links such as [December 6](https://cjessett.github.io/xc-forecaster/#2026-12-06) remain valid. The archive is still a frozen snapshot. Do not treat a historical analysis as an issued forecast.

Refresh on demand from [Historical dashboard](https://github.com/cjessett/xc-forecaster/actions/workflows/publish.yml) on main with deploy enabled. Main pushes also refresh the two cards. The existing weekly dry run does not deploy. No recurring forecast delivery is enabled. Old cards disappear when the Pacific date changes. Refresh after NOAA issues are available. Publishing later in the day still uses the original 8 AM cutoff, even after 11 AM has passed. The update time is the build start for this feed. Each source fails independently. If the workflow fails, Pages retains the previous deployment and the browser hides stale scores.

The comparison uses the [HRRR distance-assisted ranking](results/distance-rank.md) and [GFS three-hour cooling candidate](results/cooling.md). HRRR uses the 06 UTC issue valid at 11 Pacific. GFS uses 00 UTC on the same UTC calendar date as the Pacific decision day, valid 90 hours later at 18 UTC three dates ahead. The 850 hPa wind is a pressure-level proxy. NOAA file timestamps must precede both build time and the 8 AM decision. These rankings do not pass the probability or distance release gates. They cannot establish launch safety.

The frozen CSV contains 196 day-level weather feature vectors rounded to five decimals and the regional best recorded triangle distance. No tracks, pilots, raw model files or individual flight records are needed for daily scoring. Fit using only seasons ending before the target season. For December 2026 the reference has 175 dates. Report the rounded share of those dates scoring below the target. This compares against days with recorded triangles and is neither an all-day rank nor a calibrated likelihood. The comparison lists may also include completed dates from the current season before issue day. Order by RMS forecast differences in prior-season standard deviation units, excluding calendar terms and outcomes. A warning above one unit is descriptive. The exceptional subset uses strict greater than 100 km.

To reproduce the aggregate table use the pinned [Ridgecast metadata](results/distance-rank.md), [calendar](results/calendar-fill.md) and [synoptic](results/synoptic.md) inputs. Ordinary builds only need the committed table. Review any refresh of the reference dates, cutoffs and version pins together.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.publish.outlook reference inputs/calendar inputs/synoptic inputs/flights
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.publish.outlook web/dist/outlook.json
```

Verify the deployed JSON and both model statuses. Run the archive smoke check above and test the forecast at 375 px with keyboard navigation, an unavailable source and a previous Pacific date. Revert the P2-live merge for a full rollback.

### Daily forecast range

The feed now covers today through day 15 at the target hours. Each card has a zero-based offset from the Pacific issue date. Today and tomorrow have HRRR 06Z valid 11 AM Pacific and GFS 00Z valid 18 UTC. Remaining dates have GFS only. The last GFS pair uses f375 and f378. The next local morning would need f402, past the end of the run. The next HRRR morning after tomorrow would need f060 or f061, past the extended run. Keep the decision cutoff on the issue date including across clock changes. Four workers share the fetch queue, and missing fields disable just the affected card.

Only same-day HRRR and day-three GFS have matching historical evaluation for the displayed method. Other cards apply the same source's historical reference at a different lead and show a warning. Matching days use the same historical reference as the rank. ECMWF has no supported score here. The [KNN study](results/knn.md) is separate. Do not present scores as probabilities or use these comparisons as flight safety guidance.

To check the published build, verify 18 distinct model/date pairs across 16 dates, inspect unavailable sources and confirm the last button shows day 15. Keyboard activation and narrow layouts should expose the selected date's comparisons. The manual refresh and Pacific freshness rules above still apply.
