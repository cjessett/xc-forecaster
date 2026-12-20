"""Holdout evidence per model, lead time, route and metric."""
from collections import defaultdict
from statistics import correlation, fmean, StatisticsError
from xc.analysis.v1 import season
from xc.analysis.x3 import percentile


def scorecard(rows):
    groups = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in ("source", "horizon_hours", "route", "metric"))
        if r["trained_through"] >= season(r["day"]) or r["day"] in groups[key]:
            raise ValueError("require one held-out value per day")
        groups[key][r["day"]] = r
    return {k: evaluate(list(group.values())) for k, group in groups.items()}


def evaluate(rows):
    scored = [r for r in rows if all(r.get(k) is not None for k in ("actual", "prediction", "baseline"))]
    n = len(scored)
    result = dict(days=n, missing=len(rows)-n, status="unavailable", reason="Insufficient holdout coverage")
    if not n:
        return result
    probability = scored[0]["kind"] == "probability"
    if any(r["kind"] != scored[0]["kind"] for r in scored):
        raise ValueError("mixed targets")
    if probability:
        if any(r["actual"] not in (0, 1) or not 0 <= r[k] <= 1
               for r in scored for k in ("prediction", "baseline")):
            raise ValueError("invalid probability")
        events = sum(r["actual"] for r in scored)
        bins = defaultdict(list)
        for r in scored:
            bins[min(9, int(r["prediction"]*10))].append(r)
        reliability = [(len(b), fmean(r["prediction"] for r in b), fmean(r["actual"] for r in b))
                       for _, b in sorted(bins.items())]
        result.update(events=events, reliability=reliability)
        eligible = min(events, n-events) >= 20 and sum(m*abs(p-y) for m,p,y in reliability)/n <= .05
        def loss(k):
            return fmean((r[k]-r["actual"])**2 for r in scored)
    else:
        def loss(k):
            return fmean(max(q*e, (q-1)*e) for r in scored
                         for q, v in zip((.1,.5,.9),r[k]) for e in [r["actual"]-v])
        for r in scored:
            for key in ("prediction", "baseline"):
                v = r[key]
                if len(v) != 3 or not 0 <= v[0] <= v[1] <= v[2]:
                    raise ValueError("invalid interval")
        coverage = fmean(r["prediction"][0] <= r["actual"] <= r["prediction"][2] for r in scored)
        eligible = .75 <= coverage <= .85
        result.update(coverage=coverage,width=fmean(r["prediction"][2]-r["prediction"][0] for r in scored))
        def top(key):
            return {r["day"] for r in sorted(scored, key=key, reverse=True)[:10]}
        if n >= 10:
            result["top10_overlap"] = len(top(lambda r:r["prediction"][1]) & top(lambda r:r["actual"]))
        def ranks(values):
            ordered = sorted(values)
            return [percentile(ordered, x) for x in values]
        try:
            result["spearman"] = correlation(ranks([r["actual"] for r in scored]),
                                             ranks([r["prediction"][1] for r in scored]))
        except StatisticsError:
            result["spearman"] = None
    result.update(loss=loss("prediction"), baseline=loss("baseline"))
    if n >= 100 and n >= .8*len(rows) and len({season(r["day"]) for r in scored}) >= 2:
        if eligible and result["loss"] < result["baseline"] and all(r.get("as_issued") for r in scored):
            result.update(status="validated", reason=None)
        else:
            result["reason"] = "Support, skill, calibration or issue-time gate failed"
    return result
