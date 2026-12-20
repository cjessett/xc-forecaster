from datetime import UTC, datetime, timedelta

import pytest

from xc.pipeline.audit import EXPECTED, check_fields


def test_explicit_gaps_allowed_but_duplicate_dates_and_fields_fail():
    def row(hour, name, level):
        t = datetime(2026, 12, 6, 8, tzinfo=UTC) + timedelta(hours=hour)
        return dict(valid_utc=t.isoformat(), point_id="sb", variable=name,
                    level_value=level, quality="missing", value=None)

    fields = {source: [row(*key) for key in expected] for source, expected in EXPECTED.items()}
    check_fields("2026-12-06", "sb", fields)
    with pytest.raises(ValueError, match="misplaced"):
        check_fields("2026-12-05", "sb", fields)
    fields["surface"][0] = fields["surface"][1]
    with pytest.raises(ValueError, match="unexpected"):
        check_fields("2026-12-06", "sb", fields)
