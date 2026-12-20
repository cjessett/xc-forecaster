"""Strict recorded-flight exceedances at fixed prior ability."""
from collections import Counter
from xc.analysis.d1 import fit

GRID = tuple(i/100 for i in range(1, 100))
THRESHOLDS = (100, 130)


def support(rows, threshold):
    return len({r["day"] for r in rows if r["km"] > threshold})


def distribution(train):
    counts = {t: support(train, t) for t in THRESHOLDS}
    model = fit(train, GRID) if counts[100] >= 20 else None

    def estimate(weather, ability=90):
        q = model(weather, ability) if model else []
        result = {}
        for t in THRESHOLDS:
            p = None
            if counts[t] >= 20 and q and q[0] <= t < q[-1]:
                # Midpoint of the adjacent CDF levels bracketing the strict threshold.
                p = (sum(v > t for v in q) + .5) / 100
            result[t] = dict(probability=p, event_days=counts[t])
        return result
    return estimate


def calibration(train, test):
    if {r["day"] for r in train} and test and max(r["day"] for r in train) >= min(r["day"] for r in test):
        raise ValueError("overlap")
    predict = distribution(train)
    estimates = [predict(r, r["ability_rank"]) for r in test]
    sizes = Counter(r["day"] for r in train)
    result = {}
    for t in THRESHOLDS:
        base = sum((r["km"] > t)/sizes[r["day"]] for r in train) / len(sizes) if sizes else None
        pairs = [(r, e[t]["probability"]) for r, e in zip(test, estimates)
                 if e[t]["probability"] is not None]
        groups = Counter(r["day"] for r, _ in pairs)
        def mean(fn):
            return sum(fn(p, int(r["km"] > t))/groups[r["day"]] for r, p in pairs)/len(groups) if groups else None
        result[t] = dict(days=len(groups), event_days=support([r for r, _ in pairs], t),
                         observed=mean(lambda p, y: y), predicted=mean(lambda p, y: p),
                         brier=mean(lambda p, y: (p-y)**2), baseline=mean(lambda p, y: (base-y)**2))
    return result
