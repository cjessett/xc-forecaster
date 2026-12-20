# R3 profile experiment • Santa Barbara

- [x] Freeze the existing 268 dates per model and four earlier-season training folds. Use only Ridgecast archive metadata for recorded triangles strictly over 100 km.
- [x] Check NOAA GRIB samples, issue and availability cutoffs, profile geometry and units.
- [ ] Collect both matched archives once. Check completeness before scoring.
- [ ] Compare against calendar, deployed score and reduced GFS. Count rescued and lost events, known false alerts and unknown alerts.
- [ ] Inspect distance bands, sensitivity without Dec 6 and remaining misses. Record a decision before further experiments.

Test each addition separately to the deployed feature set. Use strongest adjacent warming (K) and base above model terrain (m, both zero if absent), 2 m to 850 and 850 to 700 hPa lapse rates (K/km), 850 and 700 hPa RH (%), and downward shortwave plus sensible heat flux (W/m²). Also test all together and one interaction, low lapse rate divided by one plus wind speed in m/s. Fixed levels 925, 900, 850, 800, 750 and 700 hPa only above model terrain. Thin caps may escape detection.

HRRR 06Z valid 11 AM Pacific, GFS 00Z three days earlier valid 18Z on target day. Only files available by 8 AM Pacific on issue day. GFS fluxes average the preceding six hours, HRRR samples the valid instant. Use each model independently.

Use the existing distance-assisted score, training upper quartile and top ten recorded days per season. Inspect 2024 through partial 2027, training on earlier seasons only. Aim for at least 13 of 15 with fewer than 30 known false alerts. Seasons have already informed research. Require independent replication before promotion. No live changes or probabilities.

Deferred until this comparison is complete are boundary layer depth, vertical motion, inhibition, terrain-relative flow and antecedent wetness.
