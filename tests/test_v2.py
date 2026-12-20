from datetime import date, timedelta
from xc.verification.scorecard import scorecard


def test_independent_gates():
    rows = [dict(day=str(date(2023,5,1)+timedelta(days=i)), trained_through=2022,
                 source="IFS", horizon_hours=24, route="triangle", metric="100", kind="probability",
                 actual=i%2, prediction=i%2, baseline=.5, as_issued=True) for i in range(140)]
    result = scorecard(rows+[dict(rows[0], metric="130", prediction=None)])
    assert [r["status"] for r in result.values()] == ["validated", "unavailable"]
    distances = [dict(r,kind="distance",actual=i,prediction=[0,i,200],baseline=[0,80,150])
                 for i,r in enumerate(rows)]
    assert next(iter(scorecard(distances).values()))["top10_overlap"] == 10
