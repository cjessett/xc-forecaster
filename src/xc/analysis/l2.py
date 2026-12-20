"""Recorded first productive launch CDF conditional on a recorded success."""
from collections import defaultdict
from statistics import fmean


def onset(rows, minutes, threshold=20, delay=0, omit_first=False):
    groups = defaultdict(list)
    for r in rows:
        if r["km"] >= threshold:
            groups[r["day"]].append(r["minute"])
    offset = int(omit_first)
    times = [sorted(v)[offset] + delay for v in groups.values() if len(v) > offset]
    grid = sorted(set(minutes))
    cdf = {m: fmean(t <= m for t in times) if times else None for m in grid}
    return dict(days=len(times), recorded_by=cdf, p_onset_by=None,
                median_minute=next((m for m in grid if cdf[m] is not None and cdf[m] >= .5), None))
