import duckdb
import pytest

from xc.flights.parse import parse_snapshots
from xc.schemas.v1 import validate_row


def test_parse_contract():
    sample = {"2026-12-06": {"checked": 1, "flights": [
        dict(pilot="Example", launch="VOR", at="2026-12-06T18:00Z",
             km=23, routeType="FREE_FLIGHT")
    ]}}
    result = parse_snapshots([sample], source_revision="fixture", key=b"test")
    validate_row("flights", result.flights[0])
    validate_row("coverage", result.coverage[0])
    with pytest.raises(ValueError, match="extra"):
        validate_row("flights", dict(result.flights[0], pilot="private"))


def test_weather_parquet(tmp_path):
    row = dict(source="example", run_utc=None, valid_utc="2026-12-06T18:00Z",
               point_id="sb", level_kind="pressure", level_value=850,
               variable="temperature", value=4.5, unit="degC", available_utc=None,
               model_terrain_m=900, quality="synthetic", source_revision="fixture")
    validate_row("weather", row)
    with pytest.raises(ValueError, match="degC"):
        validate_row("weather", dict(row, unit="K"))
    with pytest.raises(ValueError, match="missing"):
        validate_row("weather", {})
    path = str(tmp_path / "sample.parquet")
    with duckdb.connect() as db:
        db.sql("SELECT payload.* FROM (SELECT ? AS payload)", params=[row]).to_parquet(path)
        stored = db.read_parquet(path)
        assert dict(zip(stored.columns, stored.fetchone())) == row
