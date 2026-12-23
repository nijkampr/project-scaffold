import datetime
import unittest

from helpers import ShopCase
from toolhire.errors import HireError
from toolhire.rules import shifts


class ShiftRuleTest(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(shifts.clock("08:30"), 510)
        with self.assertRaises(HireError):
            shifts.clock("24:00")

    def test_shifts_that_touch_do_not_clash(self):
        self.assertFalse(shifts.overlap(480, 720, 720, 900))
        self.assertTrue(shifts.overlap(480, 721, 720, 900))

    def test_a_long_shift_has_an_unpaid_break(self):
        self.assertEqual(shifts.paid_minutes(480, 810), 330)
        self.assertEqual(shifts.paid_minutes(480, 990), 480)

    def test_week(self):
        monday, sunday = shifts.week_of(datetime.date(2026, 5, 7))
        self.assertEqual((monday.day, sunday.day), (4, 10))


class RosterTest(ShopCase):
    def person(self, name="Koen", role="counter"):
        return self.ok("staff", "add", name, "--role", role).strip()

    def shift(self, person, day="2026-05-04", start="08:00", end="16:30"):
        return self.run_shop("shift", "add", person, "--date", day, "--from", start, "--to", end)

    def test_hours_of_the_week(self):
        person = self.person()
        self.assertEqual(self.shift(person)[0], 0)
        self.assertIn("8:00", self.ok("roster", "week", "--date", "2026-05-06"))

    def test_nobody_works_twice_at_once_or_on_a_closed_day(self):
        person = self.person()
        self.shift(person)
        self.assertEqual(self.shift(person, start="16:00", end="18:00")[0], 1)
        self.ok("closed", "add", "2026-05-05", "holiday")
        self.assertEqual(self.shift(person, day="2026-05-05")[0], 1)

    def test_leaving_takes_off_later_shifts(self):
        person = self.person()
        self.shift(person, day="2026-05-04")
        self.shift(person, day="2026-05-11")
        self.assertIn("shifts taken off: 1", self.ok("staff", "leave", person, "--date", "2026-05-08"))
        self.assertEqual(self.shift(person, day="2026-05-07")[0], 1)
