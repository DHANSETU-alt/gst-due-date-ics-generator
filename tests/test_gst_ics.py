"""Tests for gst_ics.py (Python standard library unittest only).

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gst_ics  # noqa: E402

YEAR = 2027
# monthly: 12 GSTR-1 + 12 GSTR-3B + 1 GSTR-9/9C = 25
# qrmp-*: 4 GSTR-1 + 4 GSTR-3B + 8 IFF + 8 PMT-06 + 1 GSTR-9/9C = 25
EXPECTED_COUNTS = {"monthly": 25, "qrmp-22": 25, "qrmp-24": 25}
DISCLAIMER = (
    "Recheck on GST portal https://www.gst.gov.in/ for extensions. "
    "General information, not tax advice."
)


def events_by_title(filer, fragment):
    return [
        event
        for event in gst_ics.build_events(YEAR, filer)
        if fragment in event["title"]
    ]


class TestEventCounts(unittest.TestCase):
    def test_event_count_per_filer(self):
        for filer, expected in EXPECTED_COUNTS.items():
            with self.subTest(filer=filer):
                self.assertEqual(len(gst_ics.build_events(YEAR, filer)), expected)

    def test_monthly_dates(self):
        gstr1 = events_by_title("monthly", "GSTR-1")
        gstr3b = events_by_title("monthly", "GSTR-3B")
        self.assertEqual(len(gstr1), 12)
        self.assertTrue(all(event["date"].day == 11 for event in gstr1))
        self.assertEqual(len(gstr3b), 12)
        self.assertTrue(all(event["date"].day == 20 for event in gstr3b))

    def test_qrmp_dates(self):
        for filer, gstr3b_day in (("qrmp-22", 22), ("qrmp-24", 24)):
            with self.subTest(filer=filer):
                gstr1 = events_by_title(filer, "GSTR-1")
                gstr3b = events_by_title(filer, "GSTR-3B")
                iff = events_by_title(filer, "IFF")
                pmt06 = events_by_title(filer, "PMT-06")
                self.assertEqual(len(gstr1), 4)
                self.assertTrue(all(event["date"].day == 13 for event in gstr1))
                self.assertEqual(
                    [event["date"].month for event in gstr1], [1, 4, 7, 10]
                )
                self.assertEqual(len(gstr3b), 4)
                self.assertTrue(
                    all(event["date"].day == gstr3b_day for event in gstr3b)
                )
                self.assertEqual(len(iff), 8)
                self.assertTrue(all(event["date"].day == 13 for event in iff))
                self.assertTrue(
                    all("optional" in event["title"] for event in iff)
                )
                self.assertEqual(len(pmt06), 8)
                self.assertTrue(all(event["date"].day == 25 for event in pmt06))

    def test_gstr9_31_december_present_for_every_filer(self):
        for filer in EXPECTED_COUNTS:
            with self.subTest(filer=filer):
                annual = events_by_title(filer, "GSTR-9")
                self.assertEqual(len(annual), 1)
                self.assertEqual(annual[0]["date"], date(YEAR, 12, 31))


class TestUidsAndDisclaimer(unittest.TestCase):
    def test_no_duplicate_uids(self):
        for filer in EXPECTED_COUNTS:
            with self.subTest(filer=filer):
                uids = [event["uid"] for event in gst_ics.build_events(YEAR, filer)]
                self.assertEqual(len(uids), len(set(uids)))

    def test_uids_are_deterministic(self):
        first = [event["uid"] for event in gst_ics.build_events(YEAR, "monthly")]
        second = [event["uid"] for event in gst_ics.build_events(YEAR, "monthly")]
        self.assertEqual(first, second)
        self.assertEqual(
            gst_ics.render_ics(YEAR, "monthly"),
            gst_ics.render_ics(YEAR, "monthly"),
        )

    def test_disclaimer_in_every_event(self):
        for filer in EXPECTED_COUNTS:
            with self.subTest(filer=filer):
                for event in gst_ics.build_events(YEAR, filer):
                    self.assertIn(DISCLAIMER, event["description"])


class TestIcsStructure(unittest.TestCase):
    def test_ics_structure(self):
        for filer, expected in EXPECTED_COUNTS.items():
            with self.subTest(filer=filer):
                ics = gst_ics.render_ics(YEAR, filer)
                self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\n"))
                self.assertTrue(ics.endswith("END:VCALENDAR\r\n"))
                self.assertIn("VERSION:2.0\r\n", ics)
                self.assertEqual(ics.count("BEGIN:VEVENT"), expected)
                self.assertEqual(ics.count("END:VEVENT"), expected)
                self.assertEqual(ics.count("BEGIN:VALARM"), expected)
                self.assertEqual(ics.count("END:VALARM"), expected)
                # 3-day reminder on every event.
                self.assertEqual(ics.count("TRIGGER:-P3D"), expected)
                # Disclaimer survives ICS escaping (comma is escaped).
                self.assertIn("Recheck on GST portal", ics)
                self.assertIn("not tax advice", ics)
                # GSTR-9/9C on 31 December.
                self.assertIn(f"DTSTART;VALUE=DATE:{YEAR}1231", ics)

    def test_invalid_filer_and_year_rejected(self):
        with self.assertRaises(ValueError):
            gst_ics.build_events(YEAR, "weekly")
        with self.assertRaises(ValueError):
            gst_ics.build_events(1999, "monthly")


if __name__ == "__main__":
    unittest.main()
