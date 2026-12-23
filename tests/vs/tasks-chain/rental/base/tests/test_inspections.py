import datetime
import unittest

from helpers import ShopCase
from toolhire.rules import inspection


class CertificateRuleTest(unittest.TestCase):
    def test_the_end_of_a_short_month(self):
        self.assertEqual(inspection.valid_until(datetime.date(2026, 1, 31), 1), datetime.date(2026, 2, 28))
        self.assertEqual(inspection.valid_until(datetime.date(2026, 11, 30), 3), datetime.date(2027, 2, 28))

    def test_standing(self):
        today = datetime.date(2026, 5, 4)
        self.assertEqual(inspection.standing(None, today), "none")
        self.assertEqual(inspection.standing(datetime.date(2026, 5, 3), today), "expired")
        self.assertEqual(inspection.standing(datetime.date(2026, 6, 3), today), "due")
        self.assertEqual(inspection.standing(datetime.date(2026, 6, 4), today), "ok")


class InspectionTest(ShopCase):
    def test_a_passed_tool_is_not_due(self):
        self.assertIn("none", self.ok("inspection", "due", "--date", "2026-05-04"))
        self.ok("inspection", "add", "D1", "--date", "2026-05-04", "--by", "Keur BV")
        self.assertIn("every tool", self.ok("inspection", "due", "--date", "2026-05-04"))
        self.assertIn("2027-05-04", self.ok("inspection", "history", "D1"))

    def test_a_failure_needs_a_note_and_shows(self):
        args = ("inspection", "add", "D1", "--date", "2026-05-04", "--by", "Keur BV", "--result", "failed")
        self.assertEqual(self.run_shop(*args)[0], 1)
        self.ok(*args, "--note", "cord damaged")
        self.assertIn("failed", self.ok("inspection", "due", "--date", "2026-05-04"))

    def test_an_inspection_does_not_stop_a_rental(self):
        self.rent()
