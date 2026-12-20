"""Column manifests for v1. Fields may be nullable but must be present."""

COLUMNS = {
    "flights": ("flight_id", "pilot_id", "site", "launch_utc", "day", "route_raw",
                "route", "km", "speed_kph", "duration_min", "source_revision"),
    "coverage": ("day", "coverage", "checked_ms", "source_revision"),
    "days": ("day", "site", "coverage", "n_flights", "n_pilots", "first_launch_utc",
             "first_20km_utc", "best_triangle_km", "best_free_km"),
    "pilot_history": ("pilot_id", "day", "route", "prior_count", "ability_rank"),
    "weather": ("source", "run_utc", "valid_utc", "point_id", "level_kind",
                "level_value", "variable", "value", "unit", "available_utc",
                "model_terrain_m", "quality", "source_revision"),
    "features": ("day", "point_id", "source", "run_utc", "valid_utc", "feature_version"),
    "forecast": ("schema_version", "day", "issue_utc", "site", "source",
                 "horizon_hours", "reference_period", "model_version", "coverage",
                 "warnings", "xc_percentile", "atmosphere_percentile", "preferred_route",
                 "routes", "launch_bins", "window", "analogs"),
}

# Internal names after provider conversion. Never infer units from raw GRIB codes.
WEATHER_UNITS = {
    "temperature": "degC",
    "pressure": "hPa",
    "wind_u": "m/s",
    "wind_v": "m/s",
    "terrain": "m",
    "geopotential_height": "m",
    "boundary_layer_depth": "m",
    "shortwave_radiation": "W/m2",
    "sensible_heat_flux": "W/m2",
}


def validate_row(table, row):
    """Check top-level shape and canonical weather units, without coercion."""
    expected = set(COLUMNS[table])
    missing = expected.difference(row)
    extra = set(row).difference(expected)
    if missing or (extra and table != "features"):
        raise ValueError(f"{table}: missing {sorted(missing)}, extra {sorted(extra)}")
    if table == "weather":
        variable = row["variable"]
        if variable not in WEATHER_UNITS:
            raise ValueError(f"unknown weather variable {variable}")
        if row["unit"] != WEATHER_UNITS[variable]:
            raise ValueError(f"expected {WEATHER_UNITS[variable]} for {variable}")
