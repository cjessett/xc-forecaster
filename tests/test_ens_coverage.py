import json
import pytest
from xc.forecast.ens_coverage import spans, UNITS, schedule


def test_require_exact_issued_ensemble():
    issue,lead,_,_ = schedule("2026-12-06",3)
    rows = [dict(type="pf",levtype="pl",levelist="850",number=i,param=k,
                 stream="enfo",date="20261203",time="0000",step="90",
                 _offset=100*(3*i+j),_length=100)
            for i in range(1,51) for j,k in enumerate(UNITS)]
    def parse(items):
        return spans("\n".join(map(json.dumps,items)),issue,lead)
    assert parse(rows)[1,"u"]==(300,399)
    for bad in [rows[:-1],rows+rows[:1]]:
        with pytest.raises(ValueError):
            parse(bad)
    for change in [dict(step="66"),dict(time="1200"),dict(date="20261202"),dict(number=0),
                   dict(_length=3000000),dict(stream="oper"),dict(levelist="700")]:
        with pytest.raises(ValueError):
            parse(rows[:-1]+[dict(rows[-1],**change)])
