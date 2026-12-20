"""Day-balanced ridge quantile regression for recorded flights in km."""
from collections import Counter
from statistics import fmean, pstdev
from math import fsum

from xc.analysis.v1 import season
from xc.analysis.x3 import DIRECTIONS, _complete
from xc.flights.ability import pilot_history
from xc.flights.days import SITES

LEVELS = (.1, .5, .9)
FEATURES = (*DIRECTIONS, "ability_rank")


def examples(weather, flights, route, freeze_day, prior_days=5):
    index = {r["day"]: r for r in weather if _complete(r)}
    ranks = {(r["day"], r["pilot_id"]): r["ability_rank"]
             for r in pilot_history(flights, freeze_day=freeze_day, prior_days=prior_days)
             if r["route"] == route}
    return [dict(index[f["day"]], ability_rank=ranks[f["day"], f["pilot_id"]], km=f["km"])
            for f in flights if f["day"] in index and f["route"] == route and f["site"] in SITES]


def fit(rows, levels=LEVELS, features=FEATURES, balance=True):
    """Fit pinball loss with L2 slopes by cyclic coordinate minimization."""
    counts = Counter(r["day"] for r in rows)
    if len(counts) < 30:
        return None
    weights = [1 / counts[r["day"]] if balance else 1 for r in rows]
    scales = {k: (fmean(r[k] for r in rows), pstdev(r[k] for r in rows) or 1)
              for k in features}

    def design(r):
        return [1.] + [(r[k]-mean)/sd for k, (mean, sd) in scales.items()]

    columns = list(zip(*map(design, rows)))
    models = []
    for q in levels:
        if not 0 < q < 1:
            raise ValueError("invalid quantile")
        residual = [r["km"] for r in rows]
        beta = [0.] * len(columns)
        # Exact one-coordinate pinball minimum, with quadratic penalty on slopes.
        for _ in range(30):
            change = 0
            for j, x in enumerate(columns):
                knots = sorted((e/v + beta[j], abs(v)*w, q if v > 0 else 1-q)
                               for e, v, w in zip(residual, x, weights) if v)
                if not knots:
                    continue
                penalty = .1 if j else 0
                gap = fsum(w*a for _, w, a in knots)
                for value, weight, _ in knots:
                    if gap <= penalty*value + weight + 1e-10:
                        break
                    gap -= weight
                else:
                    value = gap/penalty
                new = min(value, gap/penalty) if penalty else value
                step = new - beta[j]
                beta[j] = new
                residual = [e-step*v for e, v in zip(residual, x)]
                change = max(change, abs(step))
            if change < 1e-5:
                break
        models.append(beta)

    def predict(weather, ability=90):
        x = design(dict(weather, ability_rank=ability))
        return sorted(max(0., sum(a*b for a, b in zip(x, beta))) for beta in models)
    return predict


def evaluate(rows, year, **options):
    train = [r for r in rows if season(r["day"]) < year]
    test = [r for r in rows if season(r["day"]) == year]
    model = fit(train, **options)
    if not model or not test:
        return None
    baseline = fit(train, features=())
    groups = Counter(r["day"] for r in test)

    def metrics(fn):
        loss = coverage = width = 0.
        for r in test:
            pred = fn(r, r["ability_rank"])
            weight = 1 / groups[r["day"]] / len(groups)
            coverage += weight * (pred[0] <= r["km"] <= pred[-1])
            width += weight * (pred[-1]-pred[0])
            loss += weight * fmean(max(q*e, (q-1)*e) for q, p in zip(LEVELS, pred)
                                    for e in [r["km"]-p])
        return dict(loss=loss, coverage=coverage, width=width)
    return dict(days=len(groups), fitted=metrics(model), baseline=metrics(baseline))
