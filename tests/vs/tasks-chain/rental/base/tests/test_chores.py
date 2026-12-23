import datetime
import unittest

from helpers import ShopCase
from toolhire.rules import recurring


class RecurringTest(unittest.TestCase):
    def test_following(self):
        day = datetime.date(2028, 2, 29)
        self.assertIsNone(recurring.following(day, "once"))
        self.assertEqual(recurring.following(day, "weekly"), datetime.date(2028, 3, 7))
        self.assertEqual(recurring.following(day, "yearly"), datetime.date(2029, 2, 28))
        self.assertEqual(recurring.following(datetime.date(2026, 12, 31), "monthly"), datetime.date(2027, 1, 31))


class ChoreTest(ShopCase):
    def test_one_that_comes_back_moves_on(self):
        number = self.ok("chore", "add", "Sweep the yard", "--date", "2026-05-04", "--every", "weekly").strip()
        self.assertIn("next: 2026-05-13", self.ok("chore", "done", number, "--date", "2026-05-06"))
        self.assertIn("nothing to do", self.ok("chore", "list", "--date", "2026-05-04", "--within", "0"))

    def test_one_that_is_done_once_is_finished(self):
        number = self.ok("chore", "add", "Ring the landlord", "--date", "2026-05-04").strip()
        self.assertIn("finished", self.ok("chore", "done", number, "--date", "2026-05-04"))
        self.assertEqual(self.run_shop("chore", "done", number, "--date", "2026-05-05")[0], 1)

    def test_it_is_not_given_to_somebody_who_left(self):
        person = self.ok("staff", "add", "Koen").strip()
        number = self.ok("chore", "add", "Test the extinguishers", "--date", "2026-05-04").strip()
        self.ok("chore", "give", number, person)
        self.assertIn("Koen", self.ok("chore", "list", "--date", "2026-05-04"))
        self.ok("staff", "leave", person, "--date", "2026-05-04")
        self.assertEqual(self.run_shop("chore", "give", number, person)[0], 1)
