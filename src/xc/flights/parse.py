"""Normalize decoded Ridgecast files from one pinned data revision, offline.

Pass annual date maps oldest first and the full flights.json envelope last.
Rows are JSON-compatible. Keep the same private key across runs for stable
pseudonyms. Only publish aggregates. Issues identify source positions without
copying raw names or links. Coverage describes source buckets, not flight days.
"""

import hashlib
import hmac
import json
import math
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

PACIFIC = ZoneInfo("America/Los_Angeles")
ROUTES = {"FREE_TRIANGLE": "triangle", "FAI_TRIANGLE": "triangle", "FREE_FLIGHT": "free"}


@dataclass
class Parsed:
    flights: list[dict] = field(default_factory=list)
    coverage: list[dict] = field(default_factory=list)
    issues: list[dict] = field(default_factory=list)


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _number(value):
    return type(value) in (float, int) and 0 <= value < math.inf


def _canonical(link):
    if not link:
        return None
    try:
        url = urlsplit(link)
    except ValueError:
        return None
    if url.scheme not in ("http", "https") or not url.hostname:
        return None
    path = url.path.rstrip("/")
    if not path:
        return None
    # Ridgecast links encode flight identity in the path, including season.
    return url.hostname.removeprefix("www.") + path


def _normalize(raw, revision, key, report):
    if not isinstance(raw, dict):
        report("invalid_flight")
        return None
    route = _text(raw.get("routeType"))
    if route not in ROUTES:
        report("unknown_route")
        return None
    pilot, site = _text(raw.get("pilot")), _text(raw.get("launch"))
    if not pilot or not site or not _number(raw.get("km")):
        report("invalid_required_field")
        return None
    try:
        instant = datetime.fromisoformat(_text(raw.get("at")))
        if instant.tzinfo is None:
            raise ValueError
        instant = instant.astimezone(UTC)
        day = instant.astimezone(PACIFIC).date().isoformat()
    except (ValueError, OverflowError):
        report("invalid_launch_time")
        return None

    def token(*parts):
        message = json.dumps(parts, separators=(",", ":")).encode()
        return hmac.new(key, message, hashlib.sha256).hexdigest()

    pilot_id = token("pilot", pilot)
    launch = instant.isoformat().replace("+00:00", "Z")
    link = _canonical(_text(raw.get("link")))
    if link:
        flight_id = token("link", link)
    else:
        report("fallback_id")
        flight_id = token("fallback", pilot_id, site, launch)
    speed = raw.get("avgSpeedKph")
    if speed is not None and not _number(speed):
        report("invalid_speed")
        speed = None
    return dict(flight_id=flight_id, pilot_id=pilot_id, site=site, day=day,
                launch_utc=launch, route_raw=route, route=ROUTES[route],
                km=raw["km"], speed_kph=speed, duration_min=None,
                source_revision=revision)


def parse_snapshots(annual, recent=None, *, source_revision: str, key: bytes) -> Parsed:
    """Merge valid rows in input order. Latest valid row wins on ID conflict.

    annual is an iterable of decoded history files. Missing days are unobserved.
    A checked timestamp is epoch milliseconds. Keep invalid-only buckets distinct
    from checked empty ones. Never infer a deletion from an absent recent row.
    """
    if not _text(source_revision) or not isinstance(key, bytes) or not key:
        raise ValueError("source_revision and private key bytes required")
    sources = [(f"annual[{i}]", days) for i, days in enumerate(annual)]
    if recent is not None:
        if not isinstance(recent, dict) or "days" not in recent:
            raise ValueError("expected recent snapshot with days")
        sources.append(("recent", recent["days"]))

    result = Parsed()
    rows, coverage = {}, {}
    for source, days in sources:
        if not isinstance(days, dict):
            raise ValueError(f"expected date map in {source}")
        for day, bucket in days.items():
            position = dict(source=source, day=day, index=None)

            def report(code):
                result.issues.append(dict(position, code=code))

            try:
                if date.fromisoformat(_text(day)).isoformat() != day:
                    raise ValueError
            except ValueError:
                report("invalid_date")
                continue
            if not isinstance(bucket, dict) or not isinstance(bucket.get("flights"), list):
                report("invalid_bucket")
                continue
            checked = bucket.get("checked")
            if not _number(checked) or not checked:
                checked = None
            flights = bucket["flights"]
            status = "reported" if flights else ("checked_empty" if checked else "unknown")
            previous = coverage.get(day)
            if previous and previous["coverage"] == "reported" and not flights:
                report("empty_after_reports")
                continue
            if previous and status == "unknown":
                continue
            coverage[day] = dict(day=day, coverage=status, checked_ms=checked,
                                 source_revision=source_revision)
            for index, raw in enumerate(flights):
                position["index"] = index
                row = _normalize(raw, source_revision, key, report)
                if row is None:
                    continue
                if row["day"] != day:
                    report("bucket_day_mismatch")
                identity = row["flight_id"]
                if identity in rows and rows[identity] != row:
                    report("conflicting_id")
                rows[identity] = row

    result.flights = sorted(rows.values(), key=lambda r: (datetime.fromisoformat(r["launch_utc"].replace("Z", "+00:00")), r["flight_id"]))
    result.coverage = [coverage[d] for d in sorted(coverage)]
    return result
