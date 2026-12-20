# R3-window · Issued evolution and corridor experiment

Freeze the [distance-assisted alert rule](misses.md) and compare the single-hour predictors with instability changes, wind changes and both. Use earlier July–June seasons only, at least 40 recorded training days and five of each class. Hold out seasons ending 2024–27, last partial. Compare recall for recorded triangles strictly over 100 km, known false alerts, unknown flags and paired event-week differences on the same complete days within each source. Repeat without December 6, 2026. These are reused exploratory seasons. No probability or deployment.

Use the 196 recorded dates from July 2021 plus every tenth date starting October 1 in the [803-day calendar](calendar-fill.md), 268 unique days. Retain missing weather separately. No flights enter the predictor set. Read only the existing Ridgecast metadata revision. There are 72 additional unknown outcomes, so alert counts are not full-calendar estimates.

- HRRR 06Z issued by 8 AM Pacific uses 9, 11 and 15 Pacific valid times. Use the 4,000–5,000 ft MSL lapse rate in °C/km and interpolated 5,000 ft wind speed in m/s.
- GFS 00Z three days earlier uses f087, f090 and f096, valid at 15Z, 18Z and next 00Z. These correspond to 7, 10 and 16 PST or 8, 11 and 17 PDT. Use 900 minus 850 hPa temperature in K and 850 hPa speed in m/s. Several sites share cells. These are pressure-level proxies with limited terrain resolution.
- Instability adds middle minus early and the minimum across all three times at Santa Barbara. Wind adds late minus early mean speed across nine corridor points, the maximum across both endpoints and all points, and late mean speed at Montecito, Carpinteria and Rincon. These samples cannot identify continuous soaring duration.

[Workflow](https://github.com/cjessett/xc-forecaster/actions/workflows/window.yml) uses four workers, one source at a time, with a 105 minute step limit. Break after three failures in a batch of ten. Reuse issued-windows before resuming. Do not overlap collection. Extract calendar-profiles into inputs/calendar and use pinned history files under inputs/flights. The original two late HRRR dates remain unavailable. Inspect each source report for missing events and sensitivity.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.window inputs/calendar inputs/flights window
```

## December 20 results

[Initial collection](https://github.com/cjessett/xc-forecaster/actions/runs/50658021031) and [restart](https://github.com/cjessett/xc-forecaster/actions/runs/50661851552) both succeeded. All 1,072 additional snapshots and two reports matched byte for byte after extraction. Reuse the [restart artifact](https://github.com/cjessett/xc-forecaster/actions/runs/50661851552/artifacts/17381435307) with the [calendar inputs](calendar-fill.md). All 268 dates were complete per source. Of 207 held-out dates, 135 have recorded triangles and 72 are unknown. The remaining 61 dates seed training. No new events were added.

| Source and addition | Threshold hits / 15 | Known false | Unknown flags / 72 | Top-ten hits / 15 |
|---|---:|---:|---:|---:|
| HRRR baseline | 7 | 25 | 6 | 9 |
| HRRR instability | 7 | 22 | 6 | 9 |
| HRRR wind | 5 | 27 | 6 | 7 |
| HRRR both | 5 | 28 | 7 | 7 |
| GFS baseline | 6 | 28 | 17 | 8 |
| GFS instability | 5 | 24 | 15 | 8 |
| GFS wind | 3 | 29 | 16 | 4 |
| GFS both | 5 | 27 | 15 | 5 |

The last column ranks ten recorded days per season retrospectively. Use the distance result from xc.verification.distance_rank.evaluate on the same rows and field tuples in compare. The threshold columns use only earlier seasons for the cutoff. Removing December 6 reduces every hit count by one and leaves false and unknown counts unchanged. Baseline and instability-only top-ten hits in years ending 2024–27 were 3/3, 1/5, 3/4 and 2/3 for HRRR and 3/3, 1/5, 1/4 and 3/3 for GFS. Neither recovered additional events in the hardest season.

HRRR instability removed four known false flags and added one. The same seven events were caught. The Wilson 95% interval for 7/15 is 25–70%. With only five discordant negatives, the net gain is tentative. GFS instability lost one event, with a paired week bootstrap recall difference of −7 percentage points (95% interval −21 to 0). Adding both groups changed threshold recall by −13 points for HRRR (−29 to 0) and −7 for GFS (−29 to +14). These conditional intervals omit refitting and repeated selection.

Among baseline morning HRRR alerts the median minimum lapse rates for hits and known false alerts were 7.31 and 7.29 °C/km. Median corridor wind changes were −1.71 and −1.82 m/s respectively. Both groups typically weakened. Sampling twice misses intervening peaks and a corridor mean can hide local changes. Keep HRRR instability as a candidate for independent validation. Retain the original GFS ranking. Do not deploy the combined model or infer continuous conditions.
