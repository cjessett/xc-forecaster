from datetime import date, timedelta
import json

import pytest

from xc.verification import distance_rank as rank


def test_previous_seasons_only_and_separate_unknowns(monkeypatch):
    rows = [dict(day=(date(2023, 1, 1)+timedelta(days=i)).isoformat(),
                 km=120 if i < 5 else 60, x=i) for i in range(40)]
    rows += [dict(day=f"2024-01-{i+1:02}", km=100 if i else 101, x=40-i) for i in range(11)]
    rows.append(dict(day="2024-01-12", km=None, x=50))
    targets = []

    def fit(train, test, keys):
        assert all(r["day"].startswith("2023") for r in train)
        targets.append(train[-1]["event"])
        return [r["x"] for r in test]

    monkeypatch.setattr(rank, "_fit", fit)
    fold, = rank.evaluate(rows[::-1], ("x",))["folds"]
    assert targets == [0, 0, .3]
    assert fold["distance"] == fold["events"] == 1
    assert fold["alerts"]["distance"] == dict(hits=1, false=10, unknown=1)
    assert rank.evaluate(rows, ("x",), "2024-01-01")["folds"][0]["events"] == 0
    with pytest.raises(ValueError, match="duplicate"):
        rank.evaluate(rows + rows[:1], ("x",))


def test_gfs_cutoff_and_lead(tmp_path):
    p = tmp_path / "2024-01-04.json"
    row = dict(day=p.stem, source="GFS", available_utc="2024-01-01T16:00:00+00:00",
               url="https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.20240101/00/atmos/"
                   "gfs.t00z.pgrb2.0p25.f090", **dict.fromkeys(rank.GFS, 1))
    p.write_text(json.dumps(row))
    assert rank.read_issue(p, "GFS") == row
    for change in (dict(available_utc="2024-01-01T16:00:01+00:00"), dict(url=row["url"][:-2]+"66")):
        p.write_text(json.dumps(row | change))
        with pytest.raises(ValueError, match="invalid GFS"):
            rank.read_issue(p, "GFS")
