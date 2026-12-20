from xc.forecast.ifs import ranges


def test_pressure_index():
    assert list(ranges('{"levtype":"pl","param":"u","levelist":"850","_offset":10,"_length":5}')) == [("u", 10, 14)]
    assert not list(ranges('{"levtype":"sfc","param":"10u"}'))
