# P2-guidance • Reading the Santa Barbara outlook

- [x] Display the fixed [watch](watch.md) and [agreement](agreement.md) rules with unavailable votes marked separately. No event probabilities.
- [x] Fit distance and launch estimates to earlier seasons only and compare to the seasonal baseline.
- [x] Render all available forecast dates. Verify keyboard selection and widths 320, 375, 768 and 1280.
- [ ] Check against genuinely new seasons before upgrading the experimental label.

The watch uses either smaller GFS vote at three or two days out. Confidence counts those votes plus the latest eligible HRRR vote, only when all three exist. The runs are correlated. Neither a partial vote nor a high score guarantees a flight. The calendar score remains separate. The adaptive rule and GEFS are research candidates.

## Held-out estimates

Use the same [issued forecast inputs](leads.md) and four seasonal splits (2024 through partial 2027). Train HRRR on morning issues and GFS on day three. Evaluate every lead with the matching valid date, including other leads by transfer. Historical evaluations have informed feature choices, so they are exploratory. Use only the Ridgecast snapshots at 0c8c773b783cdd446e41c572e6c376b07cbb59ac and the Santa Barbara sites in F1.

Fit day-balanced quantile regressions with month sine and cosine, adding HRRR wind and ridge lapse rate or the smaller GFS weather set. For triangles include prior pilot rank in both fits, fix prediction at rank 90 and evaluate pilots ranked at least 90 on 24 dates. Average absolute errors within date first. For timing take the earliest Pacific launch of a recorded flight of at least 20 km across routes on 121 qualifying dates with recorded triangles. Evaluate before display rounding. Weather-free errors were 30.31 km and 38.44 minutes respectively.

| Model + days | Distance MAE km | 10–90 coverage | Launch MAE min | 25–75 coverage |
|---|---:|---:|---:|---:|
| HRRR +0 | 29.01 | 61.8% | 37.79 | 45.5% |
| HRRR +1 | 28.18 | 66.0% | 36.67 | 46.3% |
| GFS +0 | 28.43 | 66.0% | 38.26 | 51.2% |
| GFS +1 | 29.02 | 66.0% | 37.98 | 51.2% |
| GFS +2 | 28.54 | 66.0% | 38.34 | 53.7% |
| GFS +3 | 28.19 | 68.8% | 39.33 | 50.4% |
| GFS +4 | 29.47 | 60.4% | 38.31 | 47.9% |
| GFS +5 | 28.86 | 71.5% | 39.0 | 47.1% |
| GFS +6 | 28.45 | 70.1% | 39.6 | 50.4% |
| GFS +7 | 28.34 | 70.1% | 39.42 | 52.1% |
| GFS +8 | 28.2 | 66.0% | 38.06 | 52.1% |
| GFS +9 | 29.75 | 66.0% | 40.02 | 53.7% |
| GFS +10 | 29.49 | 64.6% | 39.93 | 52.1% |
| GFS +11 | 28.9 | 66.7% | 40.7 | 51.2% |
| GFS +12 | 30.28 | 66.0% | 38.96 | 52.1% |
| GFS +13 | 28.76 | 75.7% | 40.78 | 52.1% |
| GFS +14 | 30.17 | 64.6% | 39.17 | 53.7% |
| GFS +15 | 29.89 | 74.3% | 38.61 | 47.9% |

Distance gains are small and intervals miss more flights than nominal. Timing has little consistent improvement over month alone. Both estimates condition on participation and reporting. A first qualifying launch cannot establish lift onset, the end of the soaring window or safety. The distance median describes a pilot scenario, not a daily maximum.

Reproduce from the pinned flights directory and the four extracted and repaired replay directories with `PYTHONPATH=src uv run --offline --locked python -m xc.verification.guidance /tmp/flights /tmp/cal /tmp/syn /tmp/windows /tmp/leads`. Run `uv run --offline --locked pytest -q` and `(cd web && npm test)`. Publish via the existing Pages workflow. An old snapshot is hidden after Pacific midnight.

Scheduled archive checks keep the original forecast command and cache behavior. The new estimates and additional issues are restricted to non-scheduled builds.
