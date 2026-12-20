# December 5–6, 2026 integration check

Use the [pinned Ridgecast data revision](https://github.com/cjessett/ridgecast/tree/0c8c773b783cdd446e41c572e6c376b07cbb59ac) and W3 surface analyses. Keep input files private. The two sample date buckets were selected from the annual and recent files before processing. The recent file had neither date. The local loader expects those pinned inputs and does not verify downloaded file hashes.

```sh
set -eu
umask 077
mkdir -p data/sample
rev=0c8c773b783cdd446e41c572e6c376b07cbb59ac
for file in history-2026.json flights.json; do
  curl -fsSL "https://raw.githubusercontent.com/cjessett/ridgecast/$rev/$file" -o "data/sample/$file"
done
export PYTHONPATH=src
for day in 05 06; do
  uv run --with blosc==1.11.3 python -m xc.weather.surface "2026-12-$day" > "data/sample/$day.jsonl"
done
uv run --offline --locked python -m xc.pipeline.sample data/sample data/sample/05.jsonl data/sample/06.jsonl
uv run --offline --locked pytest -q tests/test_J1.py
```

Weather defines the Pacific calendar. Each day contains one regional summary and 14 hourly samples. The last three hours (16–18 PST) fall on the following UTC date. Missing archive dates retain weather with a null regional summary. Reject incomplete grids or duplicate fields. Explicit null values remain missing. Never use the 14 hours as independent flight outcomes.

| PST date | Flights before / after | Pilots | First launch | First ≥20 km launch | Best triangle km | Best free km |
|---|---:|---:|---|---|---:|---:|
| Dec 5 | 4 / 4 | 3 | 10:46:38 | None | None | 14.701 |
| Dec 6 | 28 / 28 | 26 | 10:12:45 | 10:12:45 | 144.099 | 75.901 |

Zero parser issues across the two selected days. The first recorded 20 km qualifying flight identifies a launch time only. A precise thermal onset cannot be recovered.

| PST | Dec 5 top ft MSL | Dec 6 top ft MSL | Dec 5 / 6 solar W/m² | Dec 5 / 6 sensible W/m² |
|---|---:|---:|---:|---:|
| 09 | 3633 | 3951 | 365 / 351 | −18 / 0 |
| 10 | 4094 | 5041 | 507 / 490 | 13 / 31 |
| 11 | 4442 | 5735 | 588 / 572 | 87 / 54 |

Top means model terrain plus HRRR boundary-layer depth. Both days use the same Santa Barbara point. The differing participation, lack of a recorded triangle on Dec 5 and tiny sample prevent causal or probability claims. These figures check integration only.
