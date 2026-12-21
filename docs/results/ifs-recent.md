# R3-ifs-recent • Santa Barbara three-day wind replay

## Comparison plan

Follow the [ENS availability audit](ens-coverage.md) and [global wind protocol](global-replay.md). Take the 147 sampled target days from October 7, 2024 onward. Use 00 UTC issues three dates earlier, valid 18 UTC at 90 hours. Require the archived index and field timestamps by 08 Pacific on the issue date. Modification times proxy for availability. Retain previously validated AWS IFS pairs and request only missing deterministic pairs from the Google mirror. Do not use a later cycle, analysis, or partial wind pair.

Compare calendar, GFS and IFS 850 hPa wind speed plus east and north components. Measure strict recorded Santa Barbara triangles over 100 km using the pinned Ridgecast metadata behind config/outlook.csv. Test seasons ending June 2026 and partial 2027 with earlier seasons only, at least 40 recorded training days, five cases per class and ten recorded test days. Require the same support for each comparison. Rank ten recorded days per season, breaking ties by earlier date. Also compare the ten lightest winds.

For alerts, use the inclusive training rank above 75% as in the watch study and separately count recorded false alerts and sampled unknowns. For a secondary test, refit the smaller GFS watch score on those same earlier dates, then add the three IFS wind predictors. Keep its original blended distance and binary target. This is a matched day-three component test. The live watch uses a longer history and also consults day two. Do not choose a new threshold or change deployment. Repeat excluding the record day.
