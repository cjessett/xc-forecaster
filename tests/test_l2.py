from xc.analysis.l2 import onset


def test_delay_and_missing_reports():
    rows = [dict(day="2026-12-06", minute=612, km=35), dict(day="2026-12-06", minute=655, km=70)]
    grid = [600, 615, 630]
    result = onset(rows, grid)
    assert list(result["recorded_by"].values()) == [0, 1, 1]
    assert result["p_onset_by"] is None
    assert onset(rows, grid, delay=15)["median_minute"] == 630
    assert onset(rows, grid, omit_first=True)["median_minute"] is None
    assert onset([], grid)["recorded_by"][600] is None
