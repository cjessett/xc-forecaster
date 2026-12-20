# R3-calendar · Fill missing issued profiles

[Calendar forecast coverage](https://github.com/cjessett/xc-forecaster/actions/workflows/calendar-fill.yml) runs on merge of its workflow or manually on public main. No schedule. Check for other HRRR and GFS jobs first. Reuse the [original artifacts](distance-rank.md) and the latest calendar-v1 cache. Each calendar-profiles artifact includes the original training history. If the cache expires, restore the latest artifact before resuming. Preserve these inputs before their 30-day retention ends.

The frozen [miss audit](misses.md) identified 198/803 morning and 127/803 three-day forecasts for October–May from October 2023 through December 12, 2026. Fill only the gaps regardless of flight activity. The first ten missing dates per source must all validate before continuing. Stop on three failures in any subsequent batch of up to twenty, or after 105 minutes. Four workers share one queue. Verified profiles are moved into place atomically. Check coverage.json for errors and remaining counts. A timeout can leave just the validated profiles. Never assume an absent file means an unfavorable day.

For local replay seed calendar/HRRR and calendar/GFS with date-named JSON from training-comparison/profiles and gradient-3 respectively. Merge any newer calendar-profiles into those directories before running.

```sh
uv run --offline --locked pytest -q
PYTHONPATH=src uv run --locked --with eccodes==2.50.1 python -m xc.forecast.calendar_fill calendar
PYTHONPATH=src uv run --offline --locked python -m xc.verification.misses flights calendar/HRRR calendar/GFS
```

Use only the pinned flight metadata described in V3-distance. Hold fixed the earlier 06Z HRRR 11 AM Pacific and 00Z GFS f090 18Z fields, units and 8 AM availability gates. This pass measures missing alert burden. Keep newly covered dates outside the original labeled cohort unknown. The replay includes the original summer dates, so filter separately when reporting October–May totals. Additional valid hours and corridor samples need their own coverage manifests.
