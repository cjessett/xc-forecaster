# R3 profile experiment • Santa Barbara

- [x] Freeze the existing 268 dates per model and four earlier-season training folds. Use only Ridgecast archive metadata for recorded triangles strictly over 100 km.
- [x] Check NOAA GRIB samples, issue and availability cutoffs, profile geometry and units.
- [x] Collect both matched archives once. Check completeness before scoring.
- [x] Compare against calendar, deployed score and reduced GFS. Count rescued and lost events, known false alerts and unknown alerts.
- [x] Inspect distance bands, sensitivity without Dec 6 and remaining misses. Record a decision before further experiments.

Test each addition separately to the deployed feature set. Use strongest adjacent warming (K) and base above model terrain (m, both zero if absent), 2 m to 850 and 850 to 700 hPa lapse rates (K/km), 850 and 700 hPa RH (%), and downward shortwave plus sensible heat flux (W/m²). Also test all together and one interaction, low lapse rate divided by one plus wind speed in m/s. Fixed levels 925, 900, 850, 800, 750 and 700 hPa only above model terrain. Thin caps may escape detection.

HRRR 06Z valid 11 AM Pacific, GFS 00Z three days earlier valid 18Z on target day. Only files available by 8 AM Pacific on issue day. GFS fluxes average the preceding six hours, HRRR samples the valid instant. Use each model independently.

Use the existing distance-assisted score, training upper quartile and top ten recorded days per season. Inspect 2024 through partial 2027, training on earlier seasons only. Aim for at least 13 of 15 with fewer than 30 known false alerts. Seasons have already informed research. Require independent replication before promotion. No live changes or probabilities.

Deferred until this comparison is complete are boundary layer depth, vertical motion, inhibition, terrain-relative flow and antecedent wetness.

## Decision • December 20, 2026

Keep the live models unchanged. The [smaller GFS candidate](knn.md) remains the first challenger for independent testing. No profile variant reached 13 hits. Adding every profile field together lost three morning hits without rescuing any.

The [collection](https://github.com/cjessett/xc-forecaster/actions/runs/50682713434) returned all 536 profiles. The 61 initial recorded days seed training. Test seasons have 39, 44, 31 and 21 recorded days respectively. Among these 135 days, 15 exceed 100 km and 120 do not. Another 72 sampled days have unknown outcomes and never enter training. Unknown alerts cannot be classified. Counts do not estimate the alert burden across the full calendar.

Hits use the training threshold. The change column shows recovered / lost events versus that source's live rule. The final column uses ten picks among recorded days in each season independently of the threshold.

| Rule | Hits / 15 | Recovered / lost | Known false | Unknown | Hits / 40 picks |
|---|---:|---:|---:|---:|---:|
| Calendar | 5 | — | 36 | 13 | 7 |
| HRRR live | 7 | — | 25 | 6 | 9 |
| + inversion | 6 | 0 / 1 | 29 | 16 | 8 |
| + lapse | 7 | 1 / 1 | 26 | 4 | 8 |
| + moisture | 8 | 1 / 0 | 29 | 6 | 8 |
| + heating | 7 | 0 / 0 | 25 | 6 | 8 |
| + all four groups | 4 | 0 / 3 | 23 | 7 | 7 |
| + interaction | 6 | 0 / 1 | 24 | 5 | 8 |
| GFS live | 8 | — | 26 | 16 | 10 |
| GFS smaller | 10 | 2 / 0 | 19 | 7 | 11 |
| GFS live + inversion | 9 | 1 / 0 | 31 | 16 | 10 |
| + lapse | 10 | 3 / 1 | 24 | 13 | 9 |
| + moisture | 7 | 1 / 2 | 28 | 12 | 9 |
| + heating | 9 | 1 / 0 | 30 | 15 | 9 |
| + all four groups | 9 | 3 / 2 | 19 | 9 | 9 |
| + interaction | 7 | 2 / 3 | 25 | 13 | 10 |

Wilson 95% recall intervals are 15–58% for calendar, 25–70% for live HRRR, 30–75% for HRRR moisture and live GFS, and 42–85% for GFS lapse and smaller GFS. Relative to live, paired 95% recall differences in percentage points span 0 to +18 for HRRR moisture, −14 to +38 for GFS lapse and 0 to +29 for smaller GFS. These resample 14 event weeks, conditional on fixed fits, without correction for repeated comparisons. Removing December 6 gives 6 versus 7 hits of 14 for live HRRR versus moisture, and 7 versus 9 of 14 for live GFS versus either challenger.

### Where the misses remain

Six exceptional dates escaped every HRRR weather variant and four escaped every GFS weather variant. Three escaped both sets. In a separate post hoc morning check, flagging either live HRRR or the earlier smaller GFS captured 11 with 39 known false and 12 unknown alerts. Requiring both captured 6 with 5 known false and 1 unknown. Neither meets the goal. A morning comparison cannot inform the earlier three-day forecast.

Median lower lapse rate (K/km) and 700 hPa RH (%) by recorded distance follow. Only one HRRR and zero GFS exceptional profiles had resolved warming, compared with eight and fourteen of the other 120. Absence of resolved warming cannot rule out a shallow inversion.

| km | Days | HRRR lapse | GFS lapse | HRRR RH | GFS RH |
|---|---:|---:|---:|---:|---:|
| ≤70 | 107 | 8.56 | 8.65 | 15.76 | 17.0 |
| >70–80 | 5 | 9.42 | 8.50 | 18.72 | 20.0 |
| >80–90 | 3 | 7.72 | 8.86 | 18.84 | 10.8 |
| >90–100 | 5 | 8.35 | 8.73 | 15.17 | 17.0 |
| >100 | 15 | 8.90 | 9.15 | 10.13 | 10.6 |

The middle bands are too small to infer a monotonic relationship. The exceptional group had lower median upper-level humidity but the moisture addition reduced equal-budget hits for both sources.

## Reproduce

Use [calendar](calendar-fill.md), [synoptic](https://github.com/cjessett/xc-forecaster/actions/runs/50664386310), [windows](window.md) and [issued-profiles](https://github.com/cjessett/xc-forecaster/actions/runs/50682713434/artifacts/17388219558) extracted into separate directories. The profile ZIP matched GitHub SHA-256 3d091490a1fe8525da0de924a0bf4da4c7beafd14bff75a638c0e4016bede44f. Retain the pinned aggregate outlook.csv. No new flight collection. Artifacts expire.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.verification.profiles /tmp/cal /tmp/syn /tmp/windows /tmp/profiles
uv run --offline --locked pytest -q
```

## Follow-up checklist

- [x] Predefine one boundary-layer depth and growth comparison relative to terrain. Check grid and units before backfilling. Reuse existing issue times and compare to smaller GFS too.
- [x] Test terrain-relative wind and vertical motion next. Defer inhibition and antecedent wetness until those results are recorded.
- [x] Record all five [additional predictor comparisons](depth.md), including inhibition and wetness.
- [x] Compare the frozen rules at [all 18 issued offsets](leads.md), including the separate six-day coverage check.
- [ ] Validate frozen candidates on fresh seasons before changing live guidance. Keep probabilities withheld.
