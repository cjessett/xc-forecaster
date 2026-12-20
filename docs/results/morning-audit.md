# Issued HRRR morning screen

[Run 50617705077](https://github.com/cjessett/xc-forecaster/actions/runs/50617705077) retrieved all 135 forecasts. These dates had recorded triangle results, including 15 strictly over 100 km. The 06 UTC cycle had to be available by 8 AM Pacific. The threshold was fixed at the 90th percentile of earlier weather scores. See [protocol](morning-replay.md).

| Screen | Captured | Fell short | Recall | Precision on triangle days | Captured among ten per season |
|---|---:|---:|---:|---:|---:|
| Issued HRRR | 6 | 15 | 40% | 29% | 8 |
| Month | 2 | 11 | 13% | 15% | 5 |
| Later analysis | 6 | 10 | 40% | 38% | 9 |

The issued screen missed nine events. Wilson 95% intervals were 20–64% for recall and 14–50% for precision assuming independent days. The paired recall difference versus calendar was +26.7 percentage points. Resampling the 14 event-bearing ISO weeks 5,000 times gave a percentile interval of 0 to +53.3 points. Without December 6, recall was 5/14 versus 2/14 with a difference interval of −7.7 to +50 points. These descriptive intervals do not account for predictor selection. Do not extrapolate precision to all dates.

| Issued minus analysis | Bias | Mean absolute error |
|---|---:|---:|
| Speed, m/s | +0.30 | 0.93 |
| Inland component, m/s | +0.22 | 0.82 |
| Absolute along-ridge component, m/s | +0.28 | 0.95 |
| Lapse, °C/km | +0.07 | 0.63 |
| Shear, m/s/km | +0.12 | 1.55 |

Both sets of fields come from HRRR, so these describe model differences rather than station errors. December 6 ranked at 93.8 using the forecast versus 95.2 using the analysis. The next comparison should fit forecast inputs from earlier seasons and use a separate sample without recorded triangle outcomes to measure alert burden.

Download and unpack morning-replay. Use the pinned inputs in operations.md and run

```sh
PYTHONPATH=src uv run --offline --locked python -m xc.verification.morning inputs/weather/hrrr inputs/flights replay/profiles
uv run --offline --locked pytest -q
```

The two reports include and exclude the record. Local checks used the extracted forecast artifact and previously computed X3 and ridge profiles from the same pinned archives.
