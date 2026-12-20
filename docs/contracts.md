# Proposed v1 contracts

Use these names in independent synthetic fixtures. A0 owns executable schemas. Coordinate changes through a versioned schema PR. Python, Parquet and DuckDB for analysis. Export compact JSON for the web client. Column lists below are logical interfaces, independent of storage layout.

## Time and identity

Use UTC instants with explicit offsets. Derive day and display times with America/Los_Angeles, including daylight saving. Distances in km, duration in minutes, height in metres MSL unless explicitly AGL, temperature in °C, pressure in hPa, wind in m/s eastward u and northward v. Display feet and mph only at the edge. Null means unavailable. Distinguish missing source, no recorded flights, below terrain and insufficient support.

## Flights

- Read [Ridgecast data](https://github.com/cjessett/ridgecast/tree/data) at a pinned commit. Annual history-YYYY.json maps local dates to checked and flights. Merge flights.json days for recent coverage. Inspect shapes before assuming completeness. Preserve checked empty dates separately.
- Input fields include launch, pilot, at, km, avgSpeedKph, points, routeType, glider and link. Keep source identifiers private. Deduplicate by canonical flight link or stable fallback key and flag collisions. Prefer recent snapshot for identical IDs and report conflicting values.
- **flights** keyed by flight_id. Fields pilot_id (stable pseudonym), site, launch_utc, day, route_raw, route, km, speed_kph, duration_min, source_revision. FREE_TRIANGLE and FAI_TRIANGLE map to triangle, FREE_FLIGHT to free. Quarantine unknowns. Leave duration null without verified elapsed time semantics.
- **days** keyed by day and site, including a separate regional rollup computed from unique flights. Fields coverage, n_flights, n_pilots, first_launch_utc, first_20km_utc, best_triangle_km, best_free_km. Null maxima for missing categories. **pilot_history** keyed by pilot_id, day and route with prior_count and ability_rank computed strictly before day.

## Weather and features

- **weather** key = source, run_utc, valid_utc, point_id, level_kind, level_value, variable. Value, unit, available_utc, model_terrain_m, quality and source_revision accompany each row. For analyses use a separate analysis partition with no run; never substitute for forecasts. Track accumulation intervals and resets. Document actual or conservative release lag.
- **features** key = day, point_id, source, run_utc, valid_utc, feature_version. Columns are named physical quantities with units and coverage flags. Keep hourly histories and separate daily summaries. A forecast can use future valid times from runs available by issue_utc. An observation must have been available by that cutoff. Fit transforms only on training seasons.
- **examples** join by local day and mapped site, preserving weather-only days. For launch analysis match the latest preceding eligible measurement, retain lag and reject stale matches. For daily outcomes keep one weight per day across participating pilots. Never join all hours to all flights as independent examples.

## Public JSON

One document per day, issue_utc, site and source. Include schema_version, horizon_hours, reference_period, model_version, coverage and warnings. Use probabilities in [0,1], percentiles in [0,100]. Every estimate carries status (validated, experimental or unavailable), sample_days and reason if withheld.

- xc_percentile, atmosphere_percentile, preferred_route (triangle, free, unclear).
- routes.triangle and routes.free each contain median_km, p10_km, p90_km, p_gt100, p_gt130 and route_percentile.
- launch_bins contain time_utc, p_success, p_onset_by, n_launches, n_days and extrapolated. window contains start_utc, end_utc, duration_min and method. Unknown bounds stay null.
- analogs.all and analogs.exceptional contain day, distance_score (smaller is closer), main_differences, n_pilots, best_triangle_km, best_free_km, first_20km_utc and optional day-level links. No raw flight links or pilot identities.
