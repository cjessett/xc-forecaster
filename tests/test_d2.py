from xc.analysis.d1 import FEATURES
from xc.analysis.d2 import distribution, support


def test_sparse_strict_and_ordered():
    rows = [dict(day=str(i), km=i, **dict.fromkeys(FEATURES, 1)) for i in range(201)]
    assert support(rows, 130) == 70
    assert distribution(rows[:120]*5)({})[100]["probability"] is None
    result = distribution(rows)(rows[0])
    assert 0 < result[130]["probability"] < result[100]["probability"] < 1
