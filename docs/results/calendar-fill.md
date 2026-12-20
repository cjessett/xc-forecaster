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

## December 20 replay results

[Run 50655216833](https://github.com/cjessett/xc-forecaster/actions/runs/50655216833) saved [calendar-profiles](https://github.com/cjessett/xc-forecaster/actions/runs/50655216833/artifacts/17378711003) before reporting incomplete coverage. The artifact expires January 19, 2027. ZIP SHA-256 is `6a2388c8422b049871edd526af66a6cec1caa0bf7b47b8bbad0d5e0853148a87`. Use it directly for replay. Do not repeat collection. Added 603 HRRR and 676 GFS profiles. The two excluded HRRR 06Z f12 indexes for [April 14](https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20240414/conus/hrrr.t06z.wrfprsf12.grib2.idx) and [April 15](https://noaa-hrrr-bdp-pds.s3.amazonaws.com/hrrr.20240415/conus/hrrr.t06z.wrfprsf12.grib2.idx) 2024 both have April 18 Last-Modified timestamps. Neither proves availability by the original cutoff. Both dates have unknown outcomes.

| Frozen rule | Alerts / dates | Recorded hits / 15 | Known false | Unknown alerts |
|---|---:|---:|---:|---:|
| Month baseline | 226/803 | 6 | 39 | 181 |
| Three-day GFS | 176/803 | 6 | 28 | 142 |
| Morning HRRR | 119/801 | 7 | 25 | 87 |
| Both on paired days | 67/801 | 4 | 10 | 53 |
| Either on paired days | 227/801 | 9 | 43 | 175 |

Only 127 dates have recorded triangles. GFS flagged 50 fewer dates than the month baseline with equal hit counts. Morning flagged 14.9% of covered dates versus 21.9% for GFS. One GFS alert lacks a paired morning issue. See [the paired audit](misses.md) for uncertainty and the frozen event definition. No new event labels entered this replay. Unknown alerts cannot establish false alarm rates. Do not infer flight safety or calibrated probabilities.

To reproduce after extracting the artifact to calendar/ and preparing pinned flights/, run the following from the repository root. The month baseline fits binary events with cyclic month terms alone. All thresholds use earlier seasons only.

```sh
PYTHONPATH=src uv run --offline --locked python - <<'PY'
from collections import Counter
from pathlib import Path
from xc.analysis.exceptional import FIELDS, label
from xc.analysis.factors import _fit
from xc.analysis.v1 import season
from xc.forecast.calendar_fill import calendar
from xc.verification.distance_rank import GFS, outcomes, read_issue
from xc.verification.misses import replay

best = outcomes(Path("flights"))
days = set(Path("config/profile-days.txt").read_text().splitlines())
wanted = set(calendar())
assert best.keys() & wanted == days & wanted
flags = {}
for source, keys in (("HRRR", FIELDS), ("GFS", GFS)):
    rows = [dict(read_issue(p, source), km=best[p.stem] if p.stem in days else None)
            for p in sorted(Path("calendar", source).glob("????-??-??.json"))
            if p.stem >= "2021-07-01"]
    flags[source] = {d:r["alert"] for d,r in replay(rows, keys).items() if d in wanted}
    if source == "GFS":
        flags["month"] = {}
        for y in range(2024, 2028):
            train = [dict(r,event=label(r["km"])) for r in rows
                     if r["km"] is not None and season(r["day"]) < y]
            test = [r for r in rows if season(r["day"]) == y and r["day"] in wanted]
            scores = _fit(train, train+test, [])
            cutoff = sorted(scores[:len(train)])[3*len(train)//4]
            flags["month"].update({r["day"]:v >= cutoff for r,v in zip(test,scores[len(train):])})
for key, rule in (("both", all), ("either", any)):
    flags[key] = {d:rule([flags["HRRR"][d], flags["GFS"][d]])
                  for d in flags["HRRR"].keys() & flags["GFS"].keys()}
for key, values in flags.items():
    print(key, sum(values.values()), len(values), Counter(label(best.get(d)) for d,v in values.items() if v))
PY
```
