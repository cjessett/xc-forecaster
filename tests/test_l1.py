from xc.analysis.l1 import evaluate


def test_quiet_and_unsupported():
    rows = [dict(day=f"2024-01-{i+1:02}", quarter=40, km=35*(i%2), since=180,
                 weekend=0, habit=600, sky=0, vor=1, rank=40, solar=2, depth=500)
            for i in range(24)]
    assert evaluate(rows, []) == {}
    test = [dict(rows[0], day="2025-01-01", quarter=39),
            dict(rows[1], day="2025-01-01")]
    result = evaluate(rows, test)
    assert result[39]["p_success"] is None
    assert result[40]["observed"] == 1 and result[40]["n_days"] == 1
    assert evaluate(rows, test, 50) == {}
