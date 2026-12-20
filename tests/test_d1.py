from xc.analysis.d1 import evaluate, fit


def test_order_balance_and_exclusion():
    rows = [dict(day=f"2024-{i//20+1:02}-{i%20+1:02}", km=i, ability_rank=i) for i in range(40)]
    assert fit(rows[:29], features=()) is None
    assert fit(rows + [rows[0]]*100, features=())({}) == [3, 19, 35]
    predict = fit(rows, features=("ability_rank",))
    assert predict({}) == sorted(predict({}))
    assert predict({})[1] > predict({}, 10)[1]
    result = evaluate(rows + [dict(day="2025-02-01", km=0, ability_rank=90)], 2025,
                      features=("ability_rank",))
    assert result["days"] == 1 and result["fitted"]["coverage"] == 0
