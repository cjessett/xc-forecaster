# R3-depth • Santa Barbara issued weather

Carry forward the [profile](profile.md) cohort, thresholds, top-ten budgets, cutoffs, event definition and December 6 omission. Compare each addition separately to the deployed fit and also use the smaller three-day GFS fit as a comparator. Keep models separate. No tuning or probabilities. Use Ridgecast aggregates only.

- [x] Freeze the groups below before scoring. Verify NOAA index and GRIB fields. Use the nearest model point to Santa Barbara for scalar inputs.
- [ ] Collect 268 matched dates per model, one shared replay, no schedule.
- [ ] Compare depth then ridge flow and vertical motion then inhibition and wetness.
- [ ] Report uncertainty, tradeoffs and remaining independent validation.

1. Boundary layer depth in metres above model terrain, middle minus early depth and late minus middle depth. Use the [window hours](window.md) of 09/11/15 Pacific for HRRR and 15/18/00 UTC for GFS (last on the following UTC day). HPBL uses GRIB2 0/3/18 or [NCEP local 0/3/196](https://www.nco.ncep.noaa.gov/pmb/docs/grib2/GRIB2_parmeter_conversion_table.html). This measures modeled mixing depth, not actual climb height.
2. Late 850 hPa peak absolute along-ridge flow and mean signed inland component in m/s at Santa Barbara, Montecito, Carpinteria and Rincon. Rotate HRRR winds to true north before projection. Approximate axes, shared GFS cells and a fixed pressure proxy limit interpretation.
3. Middle 850 hPa pressure velocity in Pa/s. Negative denotes ascent.
4. Absolute surface-based CIN in J/kg at the middle hour.
5. Middle soil water fraction at the surface for HRRR or top 10 cm for GFS, plus forecast precipitation in kg/m² from 06 to 12 UTC on the target date. Use only the exact six-hour accumulation. No observed rainfall or later forecasts.

Use the original HRRR 06Z and day-three GFS 00Z runs available by 08 Pacific. Reject missing cells at sampled locations. A missing ocean cell elsewhere in a land field is permissible. Use issued-synoptics from run 50664386310 for the date list. Check the shared replay queue before restarting.
