from xc.verification.depth import compare, GROUPS


def test_uninformative_additions():
    rows = []
    for year in range(2023,2028):
        for i in range(45 if year==2023 else 12):
            day = f"{year}-0{1+i//25}-{1+i%25:02d}"
            row = dict.fromkeys(sum(GROUPS.values(),()),0)
            rows.append(dict(row,day=day,km=None if i==11 else (110 if i%5==0 else 60),speed=i%5))
    result = compare(rows,("speed",))
    for name in GROUPS:
        r = result["results"][name]
        assert r["recall"]["total"]==12 and r["rescued"]==r["lost"]==0
        assert r["unknown"]==result["results"]["base"]["unknown"]
