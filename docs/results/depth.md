# R3-depth • Santa Barbara issued weather

Carry forward the [profile](profile.md) cohort, thresholds, top-ten budgets, cutoffs, event definition and December 6 omission. Compare each addition separately to the deployed fit and also use the smaller three-day GFS fit as a comparator. Keep models separate. No tuning or probabilities. Use Ridgecast aggregates only.

- [x] Freeze the groups below before scoring. Verify NOAA index and GRIB fields. Use the nearest model point to Santa Barbara for scalar inputs.
- [x] Collect 268 matched dates per model, one shared replay, no schedule.
- [x] Compare depth then ridge flow and vertical motion then inhibition and wetness.
- [x] Report uncertainty, tradeoffs and remaining independent validation.

1. Boundary layer depth in metres above model terrain, middle minus early depth and late minus middle depth. Use the [window hours](window.md) of 09/11/15 Pacific for HRRR and 15/18/00 UTC for GFS (last on the following UTC day). HPBL uses GRIB2 0/3/18 or [NCEP local 0/3/196](https://www.nco.ncep.noaa.gov/pmb/docs/grib2/GRIB2_parmeter_conversion_table.html). This measures modeled mixing depth, not actual climb height.
2. Late 850 hPa peak absolute along-ridge flow and mean signed inland component in m/s at Santa Barbara, Montecito, Carpinteria and Rincon. Rotate HRRR winds to true north before projection. Approximate axes, shared GFS cells and a fixed pressure proxy limit interpretation.
3. Middle 850 hPa pressure velocity in Pa/s. Negative denotes ascent.
4. Absolute surface-based CIN in J/kg at the middle hour.
5. Middle soil water fraction at the surface for HRRR or top 10 cm for GFS, plus forecast precipitation in kg/m² from 06 to 12 UTC on the target date. Use only the exact six-hour accumulation. No observed rainfall or later forecasts.

Use the original HRRR 06Z and day-three GFS 00Z runs available by 08 Pacific. Reject missing cells at sampled locations. A missing ocean cell elsewhere in a land field is permissible. Use issued-synoptics from run 50664386310 for the date list. Check the shared replay queue before restarting.

## Results • December 20, 2026

The [run](https://github.com/cjessett/xc-forecaster/actions/runs/50685620185) completed all 536 source-days. The [artifact](https://github.com/cjessett/xc-forecaster/actions/runs/50685620185/artifacts/17390447042) matched SHA-256 e401e0d99298aad421853db4877dd9670c99a58a4bf440c97e399972537b94d7. Extract the same [calendar, synoptic and window inputs](profile.md#reproduce) as before.

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.verification.depth /tmp/cal /tmp/syn /tmp/windows /tmp/depth
uv run --offline --locked pytest -q
```

Train on 61, 100, 144 and 175 earlier recorded dates. Test on 135 recorded days in seasons ending 2024–27 (last partial), including 15 strict events and 120 known negatives. Unknown flags are among 72 additional sampled days only. Each addition is separate. Top counts hits at a fixed retrospective budget of ten recorded dates per season. Drop Dec 6 only for the final column.

| Fit | Hits /15 | Known false | Unknown | Top /40 | Hits /14 |
|---|---:|---:|---:|---:|---:|
| Calendar | 5 | 36 | 13 | 7 | 4 |
| HRRR | 7 | 25 | 6 | 9 | 6 |
| + depth | 7 | 32 | 10 | 7 | 6 |
| + ridge | 7 | 29 | 12 | 8 | 6 |
| + motion | 7 | 28 | 7 | 9 | 6 |
| + inhibition | 7 | 25 | 6 | 9 | 6 |
| + wetness | 5 | 27 | 5 | 9 | 5 |
| GFS | 8 | 26 | 16 | 10 | 7 |
| + depth | 5 | 16 | 10 | 9 | 4 |
| + ridge | 7 | 29 | 22 | 8 | 6 |
| + motion | 8 | 27 | 15 | 10 | 7 |
| + inhibition | 8 | 26 | 18 | 10 | 7 |
| + wetness | 8 | 26 | 10 | 11 | 7 |
| Smaller GFS | 10 | 19 | 7 | 11 | 9 |
| + depth | 6 | 15 | 5 | 10 | 5 |
| + ridge | 10 | 31 | 19 | 10 | 9 |
| + motion | 10 | 21 | 13 | 10 | 9 |
| + inhibition | 10 | 19 | 9 | 11 | 9 |
| + wetness | 9 | 18 | 5 | 11 | 9 |

Keep the existing candidates. No addition increased threshold recall. Depth recovered one GFS event while losing four, and recovered one smaller GFS event while losing five. HRRR depth kept exactly the same hits. Wilson 95% recall intervals for the three depth fits are 25–70%, 15–58% and 20–64%. Paired 95% event-week bootstrap differences against each parent are 0 to 0, −50 to +7 and −57 to 0 percentage points. A zero-width bootstrap reflects identical hits on these dates only. These exploratory intervals omit selection effects and fit uncertainty. Keep probabilities withheld.

The [frozen comparison](leads.md) covers all supported offsets. Independent season validation remains open. Do not pool results across lead times as independent events.
