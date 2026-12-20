# V3-misses · Should a three-day watch require morning confirmation?

Reproduce with the [same pinned inputs](distance-rank.md) and both original artifacts. No new network collection. Per-event diagnostics stay local. The command prints a gap count, next ten uncached dates per source, group medians, paired rules and a line for every exceptional day with morning then three-day results.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.verification.misses flights morning/profiles three
uv run --offline --locked pytest -q
```

Each model uses the distance-assisted fit from July 2021 onward with its own upper-quartile threshold frozen on earlier recorded seasons. These are alerts possible at 8 AM Pacific at each horizon. Both and either are morning decisions only. The retrospective top-ten ranking in V3-distance uses a different budget.

| Rule | Recorded >100 km caught | 95% recall interval | Known false alerts | Recorded precision |
|---|---:|---:|---:|---:|
| GFS three days out | 6/15 | 20–64% | 28 | 6/34 |
| HRRR morning | 7/15 | 25–70% | 25 | 7/32 |
| Both | 4/15 | 11–52% | 10 | 4/14 |
| Either | 9/15 | 36–80% | 43 | 9/52 |

Across 135 held-out recorded days, requiring confirmation drops 18 GFS false alerts but loses two exceptional days and overlooks three morning-only hits. Six escaped both models. Removing December 6 leaves 5, 6, 3 and 8 hits respectively among 14 events, with identical known false counts. The common calendar baseline caught 6/15 with 39 known false alerts. Wilson intervals assume independent days. Resampling 14 event weeks gives a morning minus three-day recall difference of +7 percentage points with a 95% interval of −21 to +33. No fresh validation season or calibrated probability.

HRRR flagged 10 of 115 additional days with unknown outcomes. GFS lacks that sample, so joint unknown counts and calendar-wide precision remain unavailable. A known false alert means the best recorded triangle was at most 100 km. It says nothing definitive about physical potential.

## What drove misses?

For each missed event, replace one predictor at a time with its prior training median and report which replacement increased the fitted score most. This is a diagnostic of model sensitivity. Correlated wind variables can yield physically inconsistent combinations. No causal claim or forecast error measurement follows from this test.

- HRRR had five misses most sensitive to 4,000–5,000 ft lapse rate, two to absolute along-ridge wind and one to speed. Median lapse rates for hits, misses and false alerts were 7.99, 5.82 and 7.92 °C/km. The single 11 AM lapse rate barely separated hits from false alarms. Median 5,000 ft speeds were 4.86, 2.10 and 2.01 m/s.
- GFS had three misses each most sensitive to east and north components, two to vertical wind change and one to temperature difference. Median 900–850 hPa vector wind differences were 0.87, 2.28 and 1.25 m/s for hits, misses and false alerts.

## Collection handoff

The October–May subset from October 2023 through December 12, 2026 contains 803 calendar days, including 198 HRRR and 127 GFS cached dates. The paired table above retains all months for compatibility. Check other caches before fetching any of the 605 and 676 respective gaps. Start with the ten listed per source and preserve missing outcomes. Keep separate coverage manifests for additional fields. Evaluate changes in lapse rate from 9 to 11 AM and persistence through 3 PM plus [coastal afternoon wind](corridor.md) using the same early issue. Compare on identical dates against the frozen single-hour fit. Require actual publication before the cutoff for every field. Do not substitute later analyses.
