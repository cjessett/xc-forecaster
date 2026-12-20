from xc.verification.profiles import ALL, bands, compare, variants


def test_band_boundaries():
    rows = [dict.fromkeys(ALL,0) | dict(day="2024-04-07",km=km)
            for km in (None,70,80,90,99,100,100.01)]
    assert [r["n"] for r in bands(rows).values()] == [1,1,1,2,1]


def test_profile_folds():
    rows = []
    for year in range(2023,2028):
        for i in range(45 if year==2023 else 12):
            day = f"{year}-0{1+i//25}-{1+i%25:02d}"
            row = dict.fromkeys(variants("GFS")["combined"][0],1.)
            rows.append(dict(row,day=day,km=None if i==11 else (110 if i%5==0 else 60),
                             speed=i%5,interaction=.5))
    result = compare("GFS",rows)
    assert result["folds"][0]["training"] == 44
    assert result["results"]["base"]["recall"]["total"] == 12
    assert result["results"]["combined"]["lost"] == 0
    assert result["results"]["combined"]["rescued"] == 0


def test_overlap(monkeypatch):
    from xc.verification import profiles
    monkeypatch.setattr(profiles,"replay",lambda rows,keys: rows)
    a = {i:dict(km=km,alert=True) for i,km in enumerate((110,100,None))}
    b = {i:dict(r,alert=i==0) for i,r in a.items()}
    assert profiles.overlap(a,b) == dict(either=dict(hits=1,false=1,unknown=1),
                                        both=dict(hits=1,false=0,unknown=0))
