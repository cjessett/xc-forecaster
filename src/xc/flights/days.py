"""Daily Santa Barbara outcomes from F1's normalized archive records.

Coverage refers to the archive date bucket across all sites. Counts refer only
to retained records at this site or in the regional launch set. Zero records
never implies unsuitable weather. Missing dates are left for the weather join.
"""

from collections import defaultdict
from datetime import datetime

SITES = ("EJ Bowl", "Skyport", "VOR")
REGION = "Santa Barbara"


def _summary(day, site, coverage, flights):
    # Compare instants, since ISO strings with optional fractions sort incorrectly.
    def first(min_km):
        candidates = (f["launch_utc"] for f in flights if f["km"] >= min_km)
        return min(candidates, key=datetime.fromisoformat, default=None)

    def best(route):
        return max((f["km"] for f in flights if f["route"] == route), default=None)

    return {
        "day": day,
        "site": site,
        "coverage": coverage,
        "n_flights": len(flights),
        "n_pilots": len({f["pilot_id"] for f in flights}),
        "first_launch_utc": first(0),
        "first_20km_utc": first(20),
        "best_triangle_km": best("triangle"),
        "best_free_km": best("free"),
    }


def summarize_days(flights, coverage):
    """Return v1 days rows ordered by Pacific day, then sites and region.

    Use Parsed.flights and Parsed.coverage from one reconciled F1 result.
    Exact repeats are harmless. Conflicting IDs require F1's source precedence.
    Coverage remains unknown for local launch dates absent from source buckets.
    """
    statuses = {row["day"]: row["coverage"] for row in coverage}
    groups = defaultdict(list)
    seen = {}
    for flight in flights:
        identity = flight["flight_id"]
        if identity in seen:
            if seen[identity] != flight:
                raise ValueError("conflicting flight_id: reconcile snapshots with F1")
            continue
        seen[identity] = flight
        site = flight["site"]
        if site not in SITES:
            continue
        day = flight["day"]
        statuses.setdefault(day, "unknown")
        groups[day, site].append(flight)
        groups[day, REGION].append(flight)

    return [
        _summary(day, site, statuses[day], groups[day, site])
        for day in sorted(statuses)
        for site in (*SITES, REGION)
    ]
