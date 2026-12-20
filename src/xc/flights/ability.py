"""Private route-specific pilot history. See docs/ability.md for assumptions."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from math import isfinite

from xc.flights.days import SITES


def pilot_history(flights, *, min_days=3, prior_days=5, freeze_day=None):
    """Score each observed pilot/day/route before ingesting that day's outcomes.

    Use ISO Pacific day strings. For a fixed test fold, freeze_day is the
    first withheld date. No result on or after that day enters the history.
    prior_days=0 gives the unshrunk comparison on the same eligible cohort.
    """
    if type(min_days) is not int or min_days < 1 or not isfinite(prior_days) or prior_days < 0:
        raise ValueError("expected positive minimum days and nonnegative prior weight")

    best = defaultdict(dict)
    for row in flights:
        if row["site"] not in SITES:
            continue
        group = best[row["day"], row["route"]]
        pilot = row["pilot_id"]
        group[pilot] = max(group.get(pilot, 0), row["km"])

    history = defaultdict(dict)
    totals = defaultdict(lambda: (0, 0.0))
    output = []
    for (day, route), outcomes in sorted(best.items()):
        stats = history[route]
        count, distance = totals[route]
        prior_mean = distance / count if count else 0
        scores = {pilot: (km + prior_days * prior_mean) / (n + prior_days)
                  for pilot, (n, km) in stats.items() if n >= min_days}
        ranked = sorted(scores.values())

        for pilot in sorted(outcomes):
            rank = 50.0
            if pilot in scores and len(ranked) > 1:
                left = bisect_left(ranked, scores[pilot])
                right = bisect_right(ranked, scores[pilot])
                rank = 100 * ((left + right - 1) / 2) / (len(ranked) - 1)
            output.append(dict(pilot_id=pilot, day=day, route=route,
                               prior_count=stats.get(pilot, (0, 0))[0], ability_rank=rank))

        if freeze_day is None or day < freeze_day:
            for pilot in sorted(outcomes):
                n, km = stats.get(pilot, (0, 0))
                stats[pilot] = n + 1, km + outcomes[pilot]
                count += 1
                distance += outcomes[pilot]
            totals[route] = count, distance
    return output
