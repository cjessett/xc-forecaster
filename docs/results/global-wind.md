# Global wind replay and next comparison

[Run 50618406687](https://github.com/cjessett/xc-forecaster/actions/runs/50618406687) followed the [prespecified global scoring method](global-replay.md). The pinned GFS cohort included 196 dates per lead, with 61 training dates before the first of four held-out seasons. Among 135 later dates with triangles, 15 exceeded 100 km. Entries below count events in each method's top ten dates per season (40 selected). All features are from issued NOAA GFS data except calendar terms.

| Days ahead | Calendar | Lightest 850 hPa wind | Calendar and fitted wind |
|---|---:|---:|---:|
| 3 | 7 | 3 | 6 |
| 5 | 7 | 5 | 8 |
| 7 | 7 | 5 | 3 |

Only five days out beat calendar and only by one event. These are retrospective shortlists on recorded dates. Month scores depend on how ties are broken. Calendar results differ from the morning comparison because training dates differ.

IFS retrieved 26, 32 and 23 dates, including 5, 3 and 2 events respectively. Requests at three days had 70 HTTP 503 responses before the batch stopped with 100 unattempted. At five days 75 returned 503 and 13 returned 404. At seven days 86 returned 503 and 11 returned 404. Both stopped with 76 unattempted dates. No IFS lead met training requirements. Mean absolute differences in 850 hPa speed between GFS and IFS on paired dates were 1.71, 1.54 and 3.74 m/s. These measure disagreement only. Source © ECMWF Open Data, CC BY 4.0, nearest point extraction and derived differences.

## Next experiment

[Gradient workflow](https://github.com/cjessett/xc-forecaster/actions/workflows/gradient.yml) consumes the 30-day wind-GFS artifacts above. If expired, rerun the global workflow and update the run ID after confirming identical coverage. For local checks extract each artifact in its own directory and run separately for 3, 5 and 7 days.

```sh
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.gradient inputs/wind 3 inputs/flights gradient
```

Compare adding 900 minus 850 hPa temperature in kelvin and the magnitude of the vector wind difference in m/s to the same wind classifier. These are fixed pressure differences with variable physical separation. For the Dec 6 three-day run the differences were +2.17 K and 0.11 m/s. Keep exact issues and use identical complete dates for all comparisons. Evaluate top ten event counts and mean Brier loss weighted by held-out days. Exclude Dec 6 in sensitivity. No extrapolation to unreported outcomes and no calibrated probability claim.
