import pytest
from xc.analysis.knn import neighbors, predict, target


def test_weather_only_and_self_exclusion():
    train = [dict(day=str(i),x=i,km=200-i) for i in range(4)]
    lookup = neighbors(train,("x",))
    assert [m[1] for m in lookup(train[1])] == ["0","2","3"]
    assert lookup(dict(train[1],km=0)) == lookup(train[1])
    assert lookup(dict(day="4",x=1))[0][0] == 0


def test_weights_quantiles_and_boundary():
    group = [(0,"a",100),(.5,"b",102),(1,"c",5)]
    equal = predict(group,3,False)
    assert equal["events"] == 1 and equal["best"] == equal["upper"] == 102
    assert equal["median"] == 100 and equal["effective"] == 3
    assert predict(group,3)["effective"] < 3
    assert target(100) == .5 and target(100.01) == 1
    with pytest.raises(ValueError):
        predict(group,4)
