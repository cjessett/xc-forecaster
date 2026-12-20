"""Synthetic Ridgecast snapshots only. Run with PYTHONPATH=src."""

import unittest

from xc.flights.parse import parse_snapshots

DAY = "2026-12-06"
ROW = dict(pilot="Sample Person", launch="EJ Bowl", at="2026-12-07T07:59:00Z",
           km=25, avgSpeedKph=12, routeType="FREE_TRIANGLE",
           link="https://www.xcontest.org/world/flight:example/1")
OPTIONS = dict(source_revision="fixture-revision", key=b"synthetic")


def snapshot(*rows):
    return {DAY: dict(checked=1797728093352, flights=list(rows))}


def parse(*rows):
    return parse_snapshots([snapshot(*rows)], **OPTIONS)


class ParseTests(unittest.TestCase):
    def test_replay_and_canonical_links(self):
        other = dict(ROW, link="http://xcontest.org/world/flight:example/1/?x=y#top")
        once = parse(ROW)
        self.assertEqual(once, parse_snapshots([snapshot(ROW)] * 2,
                                                {"days": snapshot(other)}, **OPTIONS))
        self.assertEqual(len(once.flights), 1)
        self.assertNotIn(ROW["pilot"], repr(once))
        self.assertNotIn("xcontest", repr(once))
        row = once.flights[0]
        self.assertEqual(row["source_revision"], OPTIONS["source_revision"])
        self.assertEqual(row["route"], "triangle")
        self.assertIsNone(row["duration_min"])

    def test_recent_wins_and_reports_conflict(self):
        updated = dict(ROW, km=30, routeType="FREE_FLIGHT")
        result = parse_snapshots([snapshot(ROW)], {"days": snapshot(updated)}, **OPTIONS)
        self.assertEqual([(f["km"], f["route"]) for f in result.flights], [(30, "free")])
        self.assertEqual(result.issues, [dict(code="conflicting_id", source="recent",
                                             day=DAY, index=0)])

    def test_fallback_collision(self):
        raw = dict(ROW, link=None)
        result = parse(raw, dict(raw, km=31), dict(raw, pilot="Someone Else"))
        self.assertEqual(len(result.flights), 2)
        self.assertIn("conflicting_id", [i["code"] for i in result.issues])
        self.assertNotIn(ROW["pilot"], repr(result))

    def test_local_midnight_and_offset(self):
        result = parse(ROW, dict(ROW, link=None, at="2026-12-07T00:00:00-08:00"))
        self.assertEqual([f["day"] for f in result.flights], [DAY, "2026-12-07"])
        self.assertEqual(result.flights[1]["launch_utc"], "2026-12-07T08:00:00Z")
        self.assertEqual(result.issues[-1]["code"], "bucket_day_mismatch")

    def test_daylight_time(self):
        result = parse(dict(ROW, at="2026-07-01T07:30:00Z"))
        self.assertEqual(result.flights[0]["day"], "2026-07-01")

    def test_quarantine(self):
        invalid = [None, {}, dict(ROW, routeType="UNKNOWN"), dict(ROW, km=None),
                   dict(ROW, km=True), dict(ROW, km=-1), dict(ROW, km=float("nan")),
                   dict(ROW, pilot=""), dict(ROW, launch=None), dict(ROW, at=None),
                   dict(ROW, at="2026-12-06T10:30")]
        result = parse(*invalid)
        self.assertFalse(result.flights)
        self.assertEqual(len(result.issues), len(invalid))
        self.assertEqual(result.coverage[0]["coverage"], "reported")

    def test_optional_fields(self):
        result = parse(dict(ROW, routeType="FAI_TRIANGLE", avgSpeedKph="bad"))
        self.assertEqual(result.flights[0]["route"], "triangle")
        self.assertIsNone(result.flights[0]["speed_kph"])
        self.assertEqual(result.issues[0]["code"], "invalid_speed")

    def test_coverage(self):
        days = snapshot()
        days["2026-12-07"] = {"flights": []}
        days["2026-12-08"] = {"checked": 1}
        days["bad"] = {}
        result = parse_snapshots([days], **OPTIONS)
        self.assertEqual([d["coverage"] for d in result.coverage], ["checked_empty", "unknown"])
        self.assertEqual([i["code"] for i in result.issues], ["invalid_bucket", "invalid_date"])

    def test_empty_update_does_not_erase_prior_evidence(self):
        result = parse_snapshots([snapshot(ROW)], {"days": snapshot()}, **OPTIONS)
        self.assertEqual(len(result.flights), 1)
        self.assertEqual(result.coverage[0]["coverage"], "reported")
        self.assertEqual(result.issues[0]["code"], "empty_after_reports")

    def test_reject_wrong_envelope(self):
        with self.assertRaises(ValueError):
            parse_snapshots([], snapshot(), **OPTIONS)
