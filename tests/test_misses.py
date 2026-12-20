import pytest

from xc.verification import misses


def test_paired_rules_and_unknowns():
    days = [f"2024-01-0{i}" for i in range(1, 6)]
    a = {d: dict(km=k, alert=x) for d, k, x in zip(days, [110, 101, 100, 99, None],
                                                 [True, True, True, False, True])}
    b = {d: dict(km=a[d]["km"], alert=x) for d, x in zip(days, [True, False, True, True])}
    result = misses.compare(a, b)
    assert result["days"] == 4
    rules = result["rules"]
    assert rules["both"]["recall"]["n"] == rules["both"]["false"] == 1
    assert rules["either"]["recall"]["n"] == rules["either"]["false"] == 2
    with pytest.raises(ValueError, match="unpaired"):
        misses.compare(a, dict(list(b.items())[1:]))
    with pytest.raises(ValueError, match="inconsistent"):
        misses.compare(a, b | {days[0]: dict(km=101, alert=False)})


def test_cutoff_and_probes_use_only_preseason_data(monkeypatch):
    rows = [dict(day=f"2023-0{i//20+1}-{i%20+1:02}", km=110 if i < 5 else 100, x=i)
            for i in range(40)]
    rows.extend([dict(day="2024-01-01", km=101, x=5), dict(day="2024-01-02", km=None, x=30)])

    def fit(train, test, fields):
        assert len(train) == 40
        assert train[5]["event"] == .5
        assert [r["x"] for r in test[-2:]] == [19.5, 19.5]
        return [r["x"] for r in test]

    monkeypatch.setattr(misses, "_fit", fit)
    result = misses.describe(misses.replay(rows, ("x",)), ("x",))
    assert result["miss"]["drag"] == {"x": 1}
    assert result["unknown"] == dict(n=1, alerts=1)
    assert result["false"]["n"] == 0
    with pytest.raises(ValueError, match="duplicate"):
        misses.replay(rows + rows[:1], ("x",))


def test_gap_plan_excludes_cached_dates_and_summer():
    from datetime import date
    plan = misses.gaps({"2024-10-01"}, date(2024, 5, 31), date(2024, 10, 12))
    assert plan["count"] == 12
    assert len(plan["next_batch"]) == 10
    assert plan["next_batch"][:2] == ["2024-05-31", "2024-10-02"]
