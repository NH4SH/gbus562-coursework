"""Offline checks for the approved-work guard; no provider calls or log writes."""
import csv
import json
import unittest
from pathlib import Path

from handoff import enforce_approved_work, enforce_date, hold, read_reply

ROOT = Path(__file__).resolve().parent
RECORDS = json.loads((ROOT / "records.json").read_text(encoding="utf-8"))
BIRCH = dict(status="draft", scope="Haul storm debris only", access="Use side lot",
             confirmed_date="2027-01-22", date_source="B2")


def guard(raw, job="BIRCH"):
    records = RECORDS[job]
    return enforce_approved_work(enforce_date(read_reply(raw), records), records)


class ApprovedWorkTests(unittest.TestCase):
    def test_birch_keeps_only_approved_hauling(self):
        self.assertEqual(guard(json.dumps(BIRCH)), BIRCH)

    def test_declined_birch_removal_holds_draft_even_with_correct_date(self):
        self.assertEqual(guard(json.dumps(dict(BIRCH, scope="Haul storm debris and remove leaning birch"))), hold())

    def test_wrong_access_holds_draft(self):
        self.assertEqual(guard(json.dumps(dict(BIRCH, access="Use main drive"))), hold())

    def test_malformed_and_wrong_date_source_still_hold(self):
        for raw in ("{", json.dumps(dict(BIRCH, date_source="B3"))):
            with self.subTest(raw=raw):
                self.assertEqual(guard(raw), hold())

    def test_original_expected_fixture_outputs_unchanged(self):
        names = ("status", "scope", "access", "confirmed_date", "date_source")
        with (ROOT.parent / "week-06" / "test-cases.csv").open(newline="", encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                with self.subTest(case=row["id"]):
                    expected = {k: row[k] for k in names}
                    self.assertEqual(guard(json.dumps(expected), row["job_id"]), expected)
