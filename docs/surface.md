# Santa Barbara surface analysis, December 6, 2026

Run from the repository root. The live command adds an isolated Blosc decoder to the uv environment for this invocation. The offline tests inject synthetic tiles.

```sh
PYTHONPATH=src uv run --with blosc==1.11.3 python -m xc.weather.surface 2026-12-06 > /tmp/surface.jsonl
uv run --offline --locked pytest -q tests/test_W3.py
```

The Santa Barbara point uses HRRR grid (226, 462), tile 3.1, row 12 and column 76. Hours are 05 through 18 Pacific inclusive, crossing the UTC date boundary. Four fields × 14 hours require 56 tile reads and 56 metadata reads. The first retrieval took 43.46 seconds for 2,569,076 payload bytes, excluding HTTP overhead. The CLI repeat took 41.68 seconds with identical rows. Runtime varies with throttling. Each row records a SHA-256 digest of metadata followed by compressed data when present. Derive object URLs from the field map and valid time. Historical analysis publication times are unknown, so availability is null and these rows must stay out of forecast replay.

## Hourly sample

Rounded display values. HGT was about 953 m MSL. The final column is (HGT + HPBL) / 0.3048, a model boundary-layer diagnostic. HPBL is a depth in metres above model terrain.

| PST | Solar W/m² | Sensible W/m² | HPBL m AGL | Top ft MSL |
|---|---:|---:|---:|---:|
| 05 | 0 | -10 | 127 | 3544 |
| 06 | 0 | -21 | 500 | 4768 |
| 07 | 5 | -10 | 206 | 3801 |
| 08 | 173 | -10 | 325 | 4193 |
| 09 | 351 | 0 | 251 | 3951 |
| 10 | 490 | 31 | 583 | 5041 |
| 11 | 572 | 54 | 795 | 5735 |
| 12 | 593 | 87 | 962 | 6282 |
| 13 | 545 | 71 | 975 | 6326 |
| 14 | 439 | 67 | 927 | 6169 |
| 15 | 282 | 25 | 954 | 6257 |
| 16 | 22 | -10 | 1180 | 6998 |
| 17 | 0 | -3 | 975 | 6327 |
| 18 | 0 | -5 | 701 | 5428 |

The [NCEP F00 inventory](https://www.nco.ncep.noaa.gov/pmb/products/hrrr/hrrr.t00z.wrfsfcf00.grib2.shtml) lists analysis fluxes. DSWRF is downward radiation. Preserve native SHTFL with positive interpreted upward into the atmosphere following the [WRF surface heat convention](https://www2.mmm.ucar.edu/wrf/site/users_guide/output_variables.html). The overnight negative and midday positive samples are consistent with this interpretation. These are rates at valid hours. Do not difference them as accumulated energy or apply this convention to another product without checking it.

The 09–10 change is a candidate feature for launch studies. The 16 peak in depth while upward heating has ceased illustrates why HPBL alone cannot determine usable soaring, actual climb heights or a minute-specific launch window. No flight records were used for this sample.
