"""Experimental hourly mixing proxy v1. Times are UTC."""
from datetime import timedelta
from xc.analysis.v1 import _instant


def window(rows, min_depth=600, max_wind=6, max_shear=5):
    """Inputs use metres AGL, W/m², m/s, m/s/km and timezone-aware timestamps."""
    points = sorted((_instant(r["valid_utc"]), i, r) for i, r in enumerate(rows))
    runs, active = [], []
    previous = None
    for t, _, r in points:
        if t == previous:
            raise ValueError("duplicate hour")
        if previous and t-previous != timedelta(hours=1):
            active = []
        previous = t
        known = all(r.get(k) is not None for k in ("depth", "heat", "wind", "shear", "growth"))
        ok = (known and r["heat"] > 0 and r["depth"] >= min_depth and r["growth"] >= 0
              and r["wind"] <= max_wind and r["shear"] <= max_shear)
        if ok:
            if not active:
                runs.append(active)
            active.append(t)
        else:
            if active and known:
                active.append(None)
            active = []
    best = max(runs, key=lambda a: sum(t is not None for t in a), default=[])
    closed = bool(best and best[-1] is None)
    valid = best[:-1] if closed else best
    start = valid[0] if len(valid) >= 2 else None
    end = valid[-1] if start and closed else None
    return dict(start_utc=start.isoformat() if start else None,
                end_utc=end.isoformat() if end else None,
                duration_min=int((end-start).total_seconds()/60) if end else None)


def sensitivity(days, launches):
    """Count recorded productive launches within bounded intervals by held-out date."""
    results = {}
    for speed in (4, 6, 8):
        intervals = {d: window(rows, max_wind=speed) for d, rows in days.items()}
        covered = [r for r in launches if r["km"] >= 20 and intervals.get(r["day"], {}).get("end_utc")]
        hits = sum(_instant(intervals[r["day"]]["start_utc"]) <= _instant(r["launch_utc"])
                   <= _instant(intervals[r["day"]]["end_utc"]) for r in covered)
        results[speed] = dict(days=len({r["day"] for r in covered}), launches=len(covered), hits=hits)
    return results
