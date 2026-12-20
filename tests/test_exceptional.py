import pytest
from xc.analysis.exceptional import label, score, FIELDS


def test_strict_and_unknown():
    assert [label(k) for k in (None, 0, 100, 100.01)] == [None, 0, 0, 1]


def test_freeze_and_support():
    rows = [dict(day=f"2024-02-{i+1:02}", km=i*10, **dict.fromkeys(FIELDS, i)) for i in range(24)]
    target = dict(rows[0], day="2025-01-01")
    assert score(rows[:15], [target]) is None
    assert score(rows, [target]) == score(rows+[target], [dict(target,km=200)])
    with pytest.raises(ValueError):
        score(rows*2, [target])
