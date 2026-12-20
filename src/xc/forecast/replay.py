"""Replay one requested issue, without substituting analyses for forecasts."""
from datetime import timedelta
from statistics import fmean
from xc.analysis.v1 import season, local_day, _instant
from xc.forecast.gfs import select

HOURS = {"morning": 3, "evening": 15, "3d": 72, "5d": 120, "7d": 168}


def replay(runs, model, issue, valid, horizon, history=()):
    valid = _instant(valid)
    cutoff = valid - timedelta(hours=HOURS[horizon])
    if model not in ("GFS", "IFS", "HRRR", "RRFS") or _instant(issue) >= valid:
        raise ValueError("issued forecast required")
    run = select(runs, model, issue, valid, cutoff)
    if not run:
        return None
    if run["level_hpa"] != 850 or run["unit"] != "m/s":
        raise ValueError("incompatible pressure or units")
    day = local_day(valid)
    prior = {}
    for h in history:
        if h["source"] != model or h["horizon"] != horizon:
            continue
        if season(h["day"]) >= season(day) or _instant(h["verified_utc"]) > cutoff:
            continue
        if h["day"] in prior:
            raise ValueError("duplicate bias day")
        prior[h["day"]] = h
    bias = {k: fmean(h["error"][k] for h in prior.values()) if len(prior) >= 30 else None
            for k in ("u", "v")}
    return dict(run=run, day=day, horizon=horizon, cutoff=cutoff.isoformat(), bias=bias,
                corrected={k: run[k]-bias[k] if bias[k] is not None else None for k in bias})


def verify(prediction, hrrr, verified_utc):
    """Score only after replay. HRRR must match the same point, level and valid instant."""
    run = prediction["run"]
    if (_instant(hrrr["valid_utc"]) != _instant(run["valid_utc"]) or hrrr["level_hpa"] != 850
            or hrrr["unit"] != "m/s" or _instant(verified_utc) < _instant(run["valid_utc"])):
        raise ValueError("invalid verification")
    return dict(day=prediction["day"], source=run["source"], horizon=prediction["horizon"],
                verified_utc=verified_utc, error={k: run[k]-hrrr[k] for k in ("u", "v")})
