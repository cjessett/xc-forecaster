"""Compare exact 00 UTC global cycles on the same observed triangle dates."""
import json
import secrets
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from math import hypot, isfinite
from pathlib import Path
from time import sleep
from urllib.error import HTTPError

from xc.analysis.exceptional import label
from xc.analysis.factors import REVISION, _fit
from xc.analysis.v1 import PACIFIC, season
from xc.flights.days import REGION, summarize_days
from xc.flights.parse import parse_snapshots
from xc.forecast import gfs, ifs


def schedule(day, offset):
    if type(offset) is not int or not 0 <= offset <= 15:
        raise ValueError("unexpected lead")
    valid = datetime.fromisoformat(day+"T18:00:00+00:00")
    issue = (valid-timedelta(days=offset)).replace(hour=0)
    cutoff = issue.astimezone(UTC).replace(hour=12).astimezone(PACIFIC).replace(hour=8)
    return issue, 24*offset+18, cutoff, valid


def obtain(source, day, offset, root):
    issue, lead, cutoff, valid = schedule(day, offset)
    path = root/f"{source}-{day}-{offset}.json"
    if path.exists():
        row = json.loads(path.read_text())
    else:
        fetch = {"IFS": ifs.fetch, "GFS": gfs.fetch}[source]
        for attempt in range(2):
            try:
                row = fetch(issue, lead)
                break
            except HTTPError as exc:
                if exc.code not in (429,500,502,503,504) or attempt:
                    return str(exc.code)
                sleep(3)
            except (OSError, ValueError, RuntimeError) as exc:
                return type(exc).__name__
    if not gfs.select([row],source,issue,valid,cutoff):
        return "late_or_wrong_cycle"
    if row["level_hpa"] != 850 or row["unit"] != "m/s" or not isfinite(hypot(row["u"],row["v"])):
        raise ValueError("invalid wind")
    if not path.exists():
        path.write_text(json.dumps(row))
    return dict(day=day, speed=hypot(row["u"],row["v"]), east=row["u"], north=row["v"])


def evaluate(rows):
    if len({r["day"] for r in rows}) != len(rows):
        raise ValueError("duplicate local day")
    folds = []
    for year in range(2024,2028):
        train = [r for r in rows if season(r["day"]) < year]
        test = sorted((r for r in rows if season(r["day"]) == year), key=lambda r:r["day"])
        positives = sum(r["event"] for r in train)
        result = dict(year=year, train=len(train), positives=positives,
                      days=len(test), events=sum(r["event"] for r in test))
        folds.append(result)
        if len(test) < 10:
            continue
        # Prespecified wind-only baseline works even with no earlier issues.
        scores = {"light": [-r["speed"] for r in test]}
        if len(train) >= 40 and min(positives,len(train)-positives) >= 5:
            scores["calendar"] = _fit(train,test,[])
            scores["wind"] = _fit(train,test,["speed","east","north"])
        for name, values in scores.items():
            ranked = sorted(zip(values,test), key=lambda p:-p[0])
            result[name] = sum(r["event"] for _,r in ranked[:10])
    return folds


def run(source, offset, flights, root):
    root.mkdir(parents=True,exist_ok=True)
    snapshots = [json.loads((flights/f"history-{year}.json").read_text()) for year in range(2016,2027)]
    parsed = parse_snapshots(snapshots,key=secrets.token_bytes(32),source_revision=REVISION)
    best = {r["day"]: r["best_triangle_km"] for r in summarize_days(parsed.flights,parsed.coverage)
            if r["site"] == REGION and r["best_triangle_km"] is not None}
    days = sorted((d for d in Path("config/profile-days.txt").read_text().splitlines()
                   if d >= "2021-07-01"),reverse=True)
    if any(d not in best for d in days):
        raise ValueError("pinned cohort mismatch")
    results, missing = [], Counter()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for start in range(0,len(days),12):
            batch = days[start:start+12]
            responses = list(pool.map(lambda d: obtain(source,d,offset,root),batch))
            for day,row in zip(batch,responses):
                if isinstance(row,str):
                    missing[row] += 1
                else:
                    results.append(dict(row,event=label(best[day])))
            print(source,offset,start+len(batch),len(results),dict(missing),flush=True)
            if all(isinstance(x,str) for x in responses) and len(batch)==12:
                missing["unattempted"] = len(days)-start-12
                break
    report = dict(source=source, lead_days=offset, eligible=len(days), missing=missing,
                  retrieved=len(results), folds=evaluate(results))
    print("GLOBAL",json.dumps(report))
    (root/"summary.json").write_text(json.dumps(report,indent=2))


if __name__ == "__main__":
    run(sys.argv[1],int(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
