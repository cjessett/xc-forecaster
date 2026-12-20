from datetime import date, timedelta
import pytest
from xc.verification.synoptic import SYNOPTIC, evaluate, patterns


def test_distance_replay_no_future_training_and_unknowns():
    rows = []
    for year, n in [(2023,40), (2024,12), (2025,12), (2026,12), (2027,12)]:
        for i in range(n):
            rows.append(dict(day=str(date(year-1,11,1)+timedelta(days=i)),
                             km=None if i == 11 and n == 12 else (105 if i%5 == 0 else 100),
                             speed=i%3, **dict.fromkeys(SYNOPTIC,1)))
    result = evaluate(rows[::-1], ("speed",))
    assert [f["training"] for f in result["folds"]] == [40,51,62,73]
    assert result["results"]["joint"]["recall"]["total"] == 12
    assert result["results"]["km"]["absolute"] >= 0
    assert result["results"]["base"]["top"] == result["results"]["weather"]["top"]
    assert patterns(rows)["unknown"]["days"] == 4
    assert patterns(rows)["event"]["depression"] == 12
    with pytest.raises(ValueError,match="duplicate"):
        evaluate(rows+rows[:1], ("speed",))
    with pytest.raises(ValueError,match="unsupported"):
        evaluate(rows[40:], ("speed",))
