# HRRR analysis coverage near Santa Barbara

Reproduce with Python 3.12 from the repository root. This optional command makes at most 20 object reads. The offline tests use fabricated metadata.

```sh
python src/xc/weather/coverage.py 2016120619 2019120619 2023010918 2024060319 2026120619
```

Each entry below gives compressed response bytes and the array dtype for one 150 × 150 tile (y.x = 3.1). The probe reads .zarray then the tile. A 404 here means absent metadata at the exact path. No assumption about adjacent hours or other products follows.

| Analysis UTC | sfc surface HPBL | prs 850mb TMP |
|---|---:|---:|
| 2016-12-06 19Z | 404 | 404 |
| 2019-12-06 19Z | 36,900 f2 | 10,134 f2 |
| 2023-01-09 18Z | 35,201 f2 | 404 |
| 2024-06-03 19Z | 58,519 f4 | 11,208 f2 |
| 2026-12-06 19Z | 58,924 f4 | 17,469 f4 |

- Hourly F00 analysis snapshots. HPBL is boundary layer depth in metres AGL. Add contemporaneous surface HGT for the top MSL. TMP at 850 hPa is in kelvin. Subtract 273.15 for degC. Neither is a time integral. Forecast runs and flux averaging require separate checks.
- For 14 hourly samples at the December 2026 sizes, budget about 1.07 MB per day for this pair on one tile, excluding metadata, transport and retries. Decoded size per field per tile is 45,000 bytes for f2 or 90,000 for f4. Reuse each tile across points.
- Read dtype from metadata for every field. Presence means nonempty response only. W3/W4 must validate decoding and mask fill values. Retry timeouts and server errors, investigate 403, and keep missing objects distinct from zeros. Do not infer continuous 2016 coverage or silently substitute another model.

References include the [Utah variable catalog and precision notes](https://mesowest.utah.edu/html/hrrr/zarr_documentation/html/zarr_variables.html), [object layout](https://mesowest.utah.edu/html/hrrr/zarr_documentation/html/zarr_HowToDownload.html) and [NCEP field inventory](https://www.nco.ncep.noaa.gov/pmb/products/hrrr/hrrr.t00z.wrfprsf02.ak.grib2.shtml).
