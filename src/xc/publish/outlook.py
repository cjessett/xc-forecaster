"""Experimental as-issued comparison for the Santa Barbara Pages site."""
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import UTC, date, datetime, timedelta
import json
from math import isfinite, sqrt
from pathlib import Path
from statistics import pstdev
import sys

from xc.analysis.exceptional import FIELDS, label
from xc.analysis.factors import _fit
from xc.analysis.v1 import PACIFIC, season
from xc.forecast import gfs, gradient, hrrr, synoptic
from xc.forecast.global_replay import schedule
from xc.forecast.triangle_replay import cycle, retry
from xc.verification.distance_rank import GFS, outcomes, read_issue

KEYS = {"HRRR": FIELDS, "GFS": GFS+("cooling_500",)}
ROOT = Path(__file__).resolve().parents[3]
REFERENCE = ROOT/"config"/"outlook.csv"


def reference(calendar, patterns, flights, path=REFERENCE):
    """Freeze only daily aggregates needed to reproduce rankings after artifact expiry."""
    best = outcomes(flights)
    with path.open("w",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(["day","best_triangle_km"]+[s+"_"+k for s in KEYS for k in KEYS[s]])
        for day in (ROOT/"config/profile-days.txt").read_text().splitlines():
            if day < "2021-07-01":
                continue
            values = [day,best[day]]
            for source, keys in KEYS.items():
                row = read_issue(calendar/source/f"{day}.json",source)
                if source == "GFS":
                    pair = json.loads((patterns/source/f"{day}.json").read_text())
                    row.update(synoptic.contrasts(source,day,pair))
                values.extend(round(row[k],5) for k in keys)
            writer.writerow(values)


def history(source):
    with REFERENCE.open() as f:
        rows = [dict(day=r["day"],km=float(r["best_triangle_km"]),
                     **{k:float(r[source+"_"+k]) for k in KEYS[source]}) for r in csv.DictReader(f)]
    if len({r["day"] for r in rows}) != len(rows) or len(rows)!=196:
        raise ValueError("incomplete reference")
    return rows


def timing(source, day, offset):
    if source == "HRRR":
        if offset not in (0,1):
            raise ValueError("outside HRRR coverage")
        issue, _, cutoff = cycle(str(date.fromisoformat(day)-timedelta(days=offset)))
        target, hours, _ = cycle(day)
        valid = target+timedelta(hours=hours)
        return issue, int((valid-issue).total_seconds()/3600), cutoff, valid
    return schedule(day,offset)


def measure(source, day, offset):
    issue, lead, cutoff, valid = timing(source, day, offset)
    if source == "HRRR":
        row = hrrr.fetch(issue,lead,cutoff,reader=retry)
        available = datetime.fromisoformat(row["available_utc"])
    else:
        row = gradient.fetch(day,offset,gfs.fetch(issue,lead))
        pair = [synoptic.fetch(source,day,i,offset) for i in (0,1)]
        row.update(synoptic.contrasts(source,day,pair,offset))
        available = max(datetime.fromisoformat(row["available_utc"]),
                        *(datetime.fromisoformat(p["available"]) for p in pair))
    if not issue <= available <= cutoff:
        raise ValueError("forecast missed cutoff")
    return dict(day=day,issue=issue.isoformat(),valid=valid.isoformat(),available=available.isoformat(),
                **{k:row[k] for k in KEYS[source]})


def rank(source, target, rows):
    keys = KEYS[source]
    prior = [r for r in rows if season(r["day"]) < season(target["day"])]
    if not all(isfinite(r[k]) for r in prior+[target] for k in keys):
        raise ValueError("invalid forecast")
    positives = sum(label(r["km"]) for r in prior)
    if len(prior)<40 or min(positives,len(prior)-positives)<5:
        raise ValueError("insufficient history")
    train = [dict(r,event=(label(r["km"])+min(1,r["km"]/100))/2) for r in prior]
    scores = _fit(train,prior+[target],keys)
    if not all(map(isfinite,scores)):
        raise ValueError("invalid fit")
    below = sum(x<scores[-1] for x in scores[:-1])
    scales = {k:pstdev(r[k] for r in prior) or 1 for k in keys}
    def distance(r):
        return sqrt(sum(((r[k]-target[k])/scales[k])**2 for k in keys)/len(keys))
    # Comparisons may include recent observed days, never used in the seasonal fit.
    comparable = sorted((r for r in rows if r["day"] < target["issue"][:10]),
                        key=lambda r:(distance(r),r["day"]))
    def matches(group):
        return [dict(day=r["day"],km=r["km"],distance=round(distance(r),2)) for r in group[:3]]
    return dict(rank=round(100*below/len(prior)),days=len(prior),below=below,
                wind=round(target["speed"]/0.44704,1),
                temperature=round(target["ridge_lapse" if source=="HRRR" else "cooling_500"],2),
                closest=matches(comparable),exceptional=matches([r for r in comparable if label(r["km"])]))


def build(now, fetch=measure, *, flights=None):
    from xc.publish.guidance import models, estimate, signals
    today = now.astimezone(PACIFIC).date()
    output = dict(as_of=str(today),generated=now.isoformat(),cards=[])
    reference_rows = {s:history(s) for s in KEYS}

    targets = {}
    fitted = {}

    def forecast(item):
        source, offset = item
        day = str(today+timedelta(days=offset))
        card = dict(source=source,day=day,offset=offset,status="unavailable")
        try:
            target = fetch(source,day,offset)
            issue, _, cutoff, valid = timing(source,day,offset)
            if (target["day"] != day or datetime.fromisoformat(target["issue"]) != issue
                    or datetime.fromisoformat(target["valid"]) != valid
                    or not issue <= datetime.fromisoformat(target["available"]) <= min(now,cutoff)):
                raise ValueError("wrong day or future issue")
            result = rank(source,target,reference_rows[source])
            targets[source,day] = target
            card.update(result,issue=target["issue"],valid=target["valid"],
                        available=target["available"],status="experimental")
        except (OSError,ValueError,RuntimeError) as exc:
            print(source,day,"unavailable",str(exc)[:120],flush=True)
        return card

    jobs = [(source,i) for i in range(16) for source in KEYS if source=="GFS" or i<2]
    with ThreadPoolExecutor(max_workers=4) as pool:
        output["cards"] = list(pool.map(forecast,jobs))
    if flights is not None:
        for card in output["cards"]:
            source,day = card["source"],card["day"]
            if card["status"]!="experimental":
                continue
            key = source,season(day)
            if key not in fitted:
                fitted[key] = models(*key,flights)
            card.update(estimate(fitted[key],targets[source,day]))

        def decision(i):
            return signals(str(today+timedelta(days=i)),i,targets,fetch,now)
        with ThreadPoolExecutor(max_workers=3) as pool:
            output["signals"] = list(pool.map(decision,range(4)))
    return output


if __name__ == "__main__":
    if sys.argv[1]=="reference":
        reference(*map(Path,sys.argv[2:]))
    else:
        from xc.publish.guidance import archive
        flights = archive(Path(sys.argv[2])) if len(sys.argv)>2 else None
        output = build(datetime.now(UTC),flights=flights)
        for card in output["cards"]:
            print(card["source"],card["day"],card["status"],flush=True)
        Path(sys.argv[1]).write_text(json.dumps(output,allow_nan=False))
