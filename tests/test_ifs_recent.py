import json
import pytest

from xc.forecast.ifs_recent import ROOT,fill,schedule,validate
from xc.verification.ifs_recent import replay


def test_reuse_and_validate_wind(tmp_path):
    day = "2025-04-03"
    issue,_,cutoff,valid = schedule(day,3)
    row = dict(source="IFS",issue_utc=issue.isoformat(),valid_utc=valid.isoformat(),
               available_utc=cutoff.isoformat(),unit="m/s",level_hpa=850,u=3,v=4,
               url=ROOT+"/20250331/00z/ifs/0p25/oper/20250331000000-90h-oper-fc.grib2")
    (tmp_path/f"IFS-{day}-3.json").write_text(json.dumps(row))
    assert fill(tmp_path,day)=="cached"
    assert validate(day,row)["speed"]==5
    for change in [dict(available_utc=valid.isoformat()),dict(url="bad"),dict(u=float("nan")),
                   dict(v=float("inf")),dict(level_hpa=700),dict(unit="mph")]:
        with pytest.raises(ValueError):
            validate(day,dict(row,**change))


def test_matching_weather_reproduces_scores_with_missing_outcomes():
    def row(year,i):
        return dict(day=f"{year}-{1+i//24:02d}-{1+i%24:02d}",
                    km=110 if i%8==0 else 100,cooling=1,cooling_500=2,east=i,north=0,speed=i,ifs_east=i,ifs_north=0,ifs_speed=i)
    train = [row(2025,i) for i in range(40)]
    test = [row(2026,i) for i in range(12)]
    test[1]["km"] = None
    report = replay(train+test)
    assert report["folds"][0]["known"]==11
    assert report["folds"][1]["training"]==51
    assert report["results"]["ifs"]==report["results"]["gfs"]
    assert report["results"]["ifs"]["recall"]["total"]==2
    assert replay(train[1:]+test)["results"]["gfs"]["recall"] is None
    with pytest.raises(ValueError):
        replay(train+test+test)


def test_offline_pairs_exclude_labels_and_reject_bad_inputs(tmp_path):
    from xc.verification.ifs_recent import dates,freeze,frozen
    day = dates()[0]
    stamp = schedule(day,3)[2].isoformat()
    row = dict(day=day,km=999,mirror="GCS",ifs_available=stamp,gfs_available=stamp,
               east=3,north=4,ifs_east=0,ifs_north=4,cooling=1,cooling_500=1)
    path = tmp_path/"winds.csv"
    freeze([row],path)
    rows,gaps = frozen(path)
    assert "km" not in path.read_text() and rows[0]["km"]!=999
    assert rows[0]["speed"]==5 and sum(gaps.values())==146
    with pytest.raises(FileExistsError):
        freeze([row],path)
    for i,bad in enumerate([[row,row],[dict(row,ifs_available=day+"T18:00Z")],
                            [dict(row,gfs_available=day+"T18:00Z")],
                            [dict(row,ifs_east=float("nan"))],[dict(row,cooling=float("inf"))]]):
        output = tmp_path/f"bad-{i}.csv"
        freeze(bad,output)
        with pytest.raises(ValueError):
            frozen(output)


def test_no_training_label_from_after_first_issue():
    days = [f"2025-05-{i+1:02d}" for i in range(30)]+[f"2025-06-{i+21:02d}" for i in range(10)]
    days += [f"2025-07-{i+1:02d}" for i in range(12)]
    with pytest.raises(ValueError,match="training overlaps"):
        replay([dict(day=d,km=90 if i%2 else 110) for i,d in enumerate(days)])
