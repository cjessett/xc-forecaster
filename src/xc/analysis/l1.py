"""Probability of a productive uploaded flight, conditional on launch."""
from collections import defaultdict
from datetime import datetime
from statistics import fmean

from xc.analysis.factors import _fit
from xc.analysis.v1 import PACIFIC
from xc.analysis.x1 import sunrise
from xc.flights.days import SITES


def examples(flights, point, weather, ranks, cutoff):
    """Weather maps local days to hourly rows. Freeze pilot history at cutoff."""
    prior = defaultdict(list)
    rows = []
    for f in sorted(flights, key=lambda x: x["day"]):
        if f["site"] not in SITES:
            continue
        t = datetime.fromisoformat(f["launch_utc"])
        local = t.astimezone(PACIFIC)
        minute = local.hour*60 + local.minute
        day, pilot = f["day"], f["pilot_id"]
        samples = prior[pilot]
        habit = fmean(m for d, m in samples if d < day) if samples and samples[0][0] < day else 660
        if day < cutoff:
            samples.append((day, minute))
        w = weather.get(day, {}).get(local.hour)
        if not w or any(w.get(k) is None for k in ("depth", "solar")):
            continue
        lag = (t-datetime.fromisoformat(w["valid_utc"])).total_seconds()/60
        if not 0 <= lag < 60:
            continue
        rows.append(dict(day=day, minute=minute, quarter=minute//15, km=f["km"],
                         since=(t-sunrise(local.date(), point)).total_seconds()/60,
                         weekend=int(local.weekday() >= 5), habit=habit, lag=lag,
                         sky=int(f["site"] == "Skyport"), vor=int(f["site"] == "VOR"),
                         rank=ranks.get((day, pilot), 50), solar=w["solar"], depth=w["depth"]))
    return rows


def evaluate(train, test, threshold=20):
    if not train or not test:
        return {}
    if max(r["day"] for r in train) >= min(r["day"] for r in test):
        raise ValueError("nonchronological split")
    labels = [dict(r, event=int(r["km"] >= threshold)) for r in train]
    support = defaultdict(set)
    for r in labels:
        support[r["quarter"]].add(r["day"])
    if len({r["event"] for r in labels}) < 2:
        return {}
    names = ["since", "weekend", "habit", "sky", "vor", "rank", "solar", "depth"]
    probs = _fit(labels, test, names)
    grouped = defaultdict(list)
    for r, p in zip(test, probs):
        grouped[r["quarter"]].append((r["day"], p, int(r["km"] >= threshold)))
    result = {}
    for q, group in grouped.items():
        n = len(support[q])
        result[q] = dict(n_launches=len(group), n_days=len({d for d, _, _ in group}),
                         train_days=n, p_success=fmean(p for _, p, _ in group) if n >= 20 else None,
                         observed=fmean(y for _, _, y in group),
                         brier=fmean((p-y)**2 for _, p, y in group) if n >= 20 else None)
    return result
