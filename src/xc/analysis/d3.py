"""Paired historical route ranks for one site, source and issue horizon."""
from random import Random
from statistics import fmean
from xc.analysis.v1 import season

ROUTES = ("triangle", "free")


def compare(target, reference, draws=999):
    prior = {}
    for r in reference:
        if r["day"] >= target["day"] or r["horizon_hours"] != target["horizon_hours"]:
            continue
        if r["trained_through"] >= season(r["day"]):
            raise ValueError("in-sample reference")
        if r["day"] in prior:
            raise ValueError("duplicate reference day")
        prior[r["day"]] = r
    result = dict(preferred_route="unclear", ranks={}, days={}, gap_interval=None)
    scores = {}
    for k in ROUTES:
        scores[k] = {d: 100 * ((r[k] < target[k]) + .5*(r[k] == target[k]))
                     for d, r in prior.items() if r.get(k) is not None and target.get(k) is not None}
        n = len(scores[k])
        result["days"][k] = n
        result["ranks"][k] = fmean(scores[k].values()) if n >= 30 else None
    result["xc_percentile"] = result["ranks"]["triangle"]
    paired = sorted(scores["triangle"].keys() & scores["free"].keys())
    result["paired_days"] = len(paired)
    if len(paired) >= 30:
        gaps = [scores["triangle"][d]-scores["free"][d] for d in paired]
        rng = Random(36)
        boot = sorted(fmean(rng.choices(gaps, k=len(gaps))) for _ in range(draws))
        lo, hi = boot[int(.025*draws)], boot[int(.975*draws)]
        result["gap_interval"] = [lo, hi]
        gap = result["ranks"]["triangle"] - result["ranks"]["free"]
        if lo > 5 and gap > 5:
            result["preferred_route"] = "triangle"
        elif hi < -5 and gap < -5:
            result["preferred_route"] = "free"
    return result
