"""Morning HRRR screen on days with observed triangle results."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from pathlib import Path
from time import sleep
from urllib.error import URLError

from xc.analysis.exceptional import label, records, score
from xc.analysis.n1 import archive
from xc.analysis.v1 import PACIFIC, season
from xc.analysis.x3 import _complete
from xc.forecast.hrrr import fetch
from xc.forecast.gfs import read


def cycle(day):
    d = date.fromisoformat(day)
    issue = datetime.combine(d, time(6), UTC)
    cutoff = datetime.combine(d, time(8), PACIFIC).astimezone(UTC)
    valid = datetime.combine(d, time(11), PACIFIC).astimezone(UTC)
    return issue, int((valid-issue).total_seconds()/3600), cutoff


def retry(*args):
    for delay in (1, 3, None):
        try:
            return read(*args)
        except (URLError, TimeoutError, ConnectionError):
            if delay is None:
                raise
            sleep(delay)


def collect(day, root):
    path = root/f"{day}.json"
    issue, lead, cutoff = cycle(day)
    if path.exists():
        cached = json.loads(path.read_text())
        if (cached["day"] == day and cached["issue_utc"] == issue.isoformat()
                and cached["cutoff_utc"] == cutoff.isoformat()
                and cached["source"] == "HRRR"
                and datetime.fromisoformat(cached["available_utc"]) <= cutoff):
            return cached
    try:
        run = fetch(issue, lead, cutoff, reader=retry)
    except (ValueError, OSError, RuntimeError) as exc:
        print(day, "missing", str(exc)[:160], flush=True)
        return None
    path.write_text(json.dumps(run, allow_nan=False))
    print(day, "retrieved", flush=True)
    return run


def evaluate(history, runs):
    """Use identical verified dates for every comparator. Unknowns never count as misses."""
    results = []
    for year in range(2024, 2028):
        cohort = sorted((r for r in history if season(r["day"]) == year and r.get("km") is not None),
                        key=lambda r: r["day"])
        observed = [r for r in cohort if runs.get(r["day"]) is not None]
        forecasts = [runs[r["day"]] for r in observed]
        if any(f["day"] != r["day"] for r, f in zip(observed, forecasts)):
            raise ValueError("date mismatch")
        result = dict(year=year, days=len(cohort), verified=len(observed),
                      events=sum(label(r["km"]) for r in cohort),
                      scored_events=sum(label(r["km"]) for r in observed))
        if observed:
            for name, scores in (("issued", score(history, forecasts)),
                                 ("calendar", score(history, forecasts, True)),
                                 ("analysis", score(history, observed))):
                if scores is None:
                    continue
                ranked = sorted(zip(scores, observed), key=lambda pair: -pair[0])
                alerts = [label(r["km"]) for p, r in ranked if p >= 90]
                result[name] = dict(hits=sum(alerts), false_alerts=len(alerts)-sum(alerts),
                                    top10_hits=sum(label(r["km"]) for _,r in ranked[:10]),
                                    top10_days=min(10,len(ranked)))
        results.append(result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("weather", "flights", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    root = args.output/"profiles"
    root.mkdir(parents=True, exist_ok=True)
    weather, outcomes = archive(args.weather, args.flights, "2026-12-12")
    reports = {r["day"]: dict(km=outcomes.get(r["day"],{}).get("best_triangle_km"))
               for r in weather if _complete(r) and r["day"] >= "2019-09-28"}
    history = list(records(args.weather, reports))
    days = sorted(r["day"] for r in history if 2024 <= season(r["day"]) <= 2027
                  and r["km"] is not None)
    if len(days) != 135:
        raise ValueError(f"unexpected pinned cohort size {len(days)}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = dict(zip(days, pool.map(lambda d: collect(d, root), days)))
    report = dict(by_season=evaluate(history, runs),
                  without_record=evaluate([r for r in history if r["day"] != "2026-12-06"], runs),
                  missing=[day for day in days if runs[day] is None])
    (args.output/"report.json").write_text(json.dumps(report, indent=2))
    for row in report["by_season"]:
        print("REPLAY", json.dumps(row))
    if not any(runs.values()):
        raise ValueError("no verified issues")


if __name__ == "__main__":
    main()
