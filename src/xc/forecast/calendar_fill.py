"""Resume the October–May issued forecast archive without selecting by outcomes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import json
from pathlib import Path
import sys

from xc.forecast import gfs, gradient, hrrr
from xc.forecast.global_replay import schedule
from xc.forecast.triangle_replay import cycle, retry
from xc.verification.distance_rank import read_issue


def calendar():
    d = date(2023, 10, 1)
    while d <= date(2026, 12, 12):
        if d.month not in (6, 7, 8, 9):
            yield d.isoformat()
        d += timedelta(days=1)


def collect(source, day):
    if source == "HRRR":
        return hrrr.fetch(*cycle(day), reader=retry)
    issue, lead, _, _ = schedule(day, 3)
    return gradient.fetch(day, 3, gfs.fetch(issue, lead))


def fill(root, fetch=collect, days=None):
    wanted = list(calendar() if days is None else days)
    if len(set(wanted)) != len(wanted):
        raise ValueError("duplicate date")
    queues = {}
    report = {}
    for source in ("HRRR", "GFS"):
        folder = root / source
        folder.mkdir(parents=True, exist_ok=True)
        missing = []
        for day in wanted:
            path = folder / f"{day}.json"
            if path.exists():
                read_issue(path, source)
            else:
                missing.append(day)
        queues[source] = missing
        report[source] = dict(cached=len(wanted)-len(missing), added=0, failures={})

    def save(item):
        source, day = item
        tmp = root / "pending" / source / f"{day}.json"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        try:
            tmp.write_text(json.dumps(fetch(source, day), allow_nan=False))
            read_issue(tmp, source)
            tmp.replace(root / source / tmp.name)
        except (OSError, RuntimeError, ValueError, KeyError) as exc:
            return str(exc)[:160]
        finally:
            tmp.unlink(missing_ok=True)
        return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        for start in range(0, max(map(len, queues.values())), 10):
            batch = [(s, d) for s, dates in queues.items() for d in dates[start:start+10]]
            errors = 0
            for (source, day), error in zip(batch, pool.map(save, batch)):
                if error is None:
                    report[source]["added"] += 1
                else:
                    report[source]["failures"][day] = error
                    errors += 1
            print("batch", start, "errors", errors, "verified",
                  {s: r["cached"]+r["added"] for s,r in report.items()}, flush=True)
            if (start == 0 and errors) or errors >= 3:
                break
    for r in report.values():
        r["remaining"] = len(wanted)-r["cached"]-r["added"]
    (root / "coverage.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    result = fill(Path(sys.argv[1]))
    if any(r["remaining"] for r in result.values()):
        raise SystemExit("incomplete archive, inspect coverage.json before resuming")
