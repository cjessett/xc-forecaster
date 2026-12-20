# Data workstream

Use [contracts](contracts.md). Paths below are relative to src/xc/ unless stated. Own matching tests/test_ID.py and tests/fixtures/ID/ at repository root. One small fixture per failure mode. Never pull the full archive for a unit test.

### A0

Integrator owns pyproject.toml, lockfile, package initialization, schemas/, .gitignore and .github/workflows/test.yml. Set up Python, pytest, DuckDB and Parquet support. Define versioned column manifests from the contracts. Pass a synthetic schema smoke test and reject a wrong unit. Document setup in README. Defer scientific dependencies to separate integrator changes when needed.

### F1

flights/parse.py. Parse annual and recent dictionaries locally. Emit normalized flight records and coverage rows. Prove idempotence on duplicate links, conflicting updates, missing values, unknown routes, checked-empty dates and a near-midnight Pacific launch. No HTTP client.

### F2

flights/days.py. Produce per-site and regional summaries from F1. Verify two flights by one pilot count once for participation. Test first productive launch across route types and a free-only day with null triangle maximum.

### F3

flights/ability.py. Start with a shrunken prior route performance rank. Document minimum history and cold-start behavior. Show that adding a record today cannot change today's ability. Keep pilot-level outputs private.

### W1

weather/coverage.py. Inspect the [HRRR variable catalog](https://mesowest.utah.edu/html/hrrr/zarr_documentation/html/zarr_variables.html). Probe one surface and one pressure field at a few dates spanning the requested years. Record units, intervals, missing periods and byte estimates in docs/hrrr.md. Distinguish unavailable data from request failure. Test offline with sample metadata.

### W2

weather/points.py and config/points.json. Map launch sites to nearby weather points. Start near 34.494033, -119.70265 for Santa Barbara and extend through Montecito, Carpinteria, Rincon, Casitas, Ojai, Upper Ojai, Santa Paula and Fillmore. Source and label approximate coordinates, terrain and local ridge orientation. Test coordinate order and unique IDs.

### W3

weather/surface.py. Read only required chunks for Dec 6, 2026, 05–18 Pacific at one point. Begin with terrain, boundary layer depth, shortwave radiation and sensible heat flux. Verify accumulation, sign and time convention. Test missing chunks and AGL-to-MSL conversion. Record bytes and runtime.

### W4

weather/profile.py. Read geopotential heights, temperature, u and v on available pressure levels. Interpolate to 3000, 4000, 5000, 6500, 8000 and 10000 ft MSL. Test a linear profile and mask below-ground or unbracketed targets. Never fill underground winds with zero.

### W5

weather/synoptic.py. Start with ERA5 500 hPa heights, a documented fixed climatology and 24-hour change. Verify geopotential conversion and day-of-year alignment. Keep normal years prior to evaluation or compute inside folds. Leave pressure gradients and closed-low tracking for later PRs.

### J1

pipeline/sample.py. Read a pinned Ridgecast snapshot and W3. Join the Dec 6 sample and a nearby comparison date, checking UTC rollover, the longest recorded triangle and counts before/after joining. Preserve weather-only dates. Record commands and aggregate results in docs/sample.md. Offline fixture must exercise the same join.

### W6

pipeline/backfill.py. Parameterize J1 by day range and provider. Partition by source and date, cache successful reads and log gaps. Add dry-run byte and storage estimates. Test restart after interruption on three dates. First run a small seasonal sample. Keep full 2016+ collection a separate, cost-reviewed operation.
