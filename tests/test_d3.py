from xc.analysis.d3 import compare


def test_paired_ambiguity():
    target = dict(day="2026-12-06", triangle=10, free=10, horizon_hours=24)
    ref = [dict(target, day=f"2025-01-{i+1:02}", trained_through=2024) for i in range(30)]
    assert compare(target, ref)["xc_percentile"] == 50
    assert compare(target, ref)["preferred_route"] == "unclear"
    assert compare(dict(target, free=None), ref)["preferred_route"] == "unclear"
    assert compare(dict(target, free=1), ref)["preferred_route"] == "triangle"
    for i, r in enumerate(ref):
        r.update(triangle=i, free=30-i)
    assert compare(target, ref)["preferred_route"] == "unclear"
