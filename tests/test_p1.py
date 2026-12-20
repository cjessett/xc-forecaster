import json
from pathlib import Path
import runpy

from xc.publish.export import export, ROUTES
from xc.analysis.d3 import compare


def test_public_only_and_fixture_contract():
    root = Path(__file__).resolve().parents[1]
    fixtures = root/"web"/"fixtures"
    data = json.loads((fixtures/"valid.json").read_text())
    data["analogs"]["all"][0]["pilot_id"] = "hidden"
    rank = dict(day=data["day"], atmosphere_percentile=0, reference_days=45)
    estimates = {k: ([None]*3, 0) for k in ROUTES}
    raw = export(rank, data["analogs"], estimates, compare(rank, []), data["issue_utc"],
                 "2019-01-01", {"pilot_id": "hidden"})
    assert "hidden" not in raw
    report = json.loads(raw)
    assert report["atmosphere_percentile"]["value"] == 0
    assert report["routes"]["triangle"]["p_gt130"]["value"] is None
    assert report["source"] == "HRRR · Ridgecast"
    # The fixture validator requires a mock source.
    report["source"] = "mock"
    runpy.run_path(str(fixtures/"validate.py"))["validate"](report)
