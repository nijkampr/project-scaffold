import unittest

from checkout_api.quota_limits import change
from checkout_api.quota_limits import store as rule_store
from checkout_api.quota_picks import intake, run, store


class PicksTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.rules = rule_store.connect(":memory:")
        self.addCleanup(self.rules.close)
        change.set_limit(self.rules, "utrecht", "P-1001", 2, "buyer")

    def order(self, number, day, units, house="7", addition="", hour=10, hall="utrecht", product="P-1001"):
        intake.take(self.conn, {"order_no": number, "hall": hall, "postcode": "3511AA", "house": house, "addition": addition,
                                "day": day, "placed_at": "2026-01-18T%02d:00:00Z" % hour,
                                "lines": [{"product": product, "name": "Sunflower oil 1 l", "units": units}]})

    def picked(self, day):
        run.run(self.conn, self.rules, day, day + "T04:00:00Z")
        return [tuple(r) for r in self.conn.execute("SELECT order_no, units FROM removals WHERE day = ? ORDER BY order_no", (day,))]

    def test_what_is_over_the_maximum_comes_off(self):
        self.order("Q1", "2026-01-20", 3)
        self.assertEqual(self.picked("2026-01-20"), [("Q1", 1)])

    def test_an_earlier_order_of_the_week_counts(self):
        self.order("Q1", "2026-01-20", 2)
        self.order("Q2", "2026-01-22", 1)
        self.assertEqual(self.picked("2026-01-20"), [])
        self.assertEqual(self.picked("2026-01-22"), [("Q2", 1)])

    def test_another_house_has_its_own(self):
        self.order("Q1", "2026-01-20", 2)
        self.order("Q2", "2026-01-20", 2, house="9")
        self.assertEqual(self.picked("2026-01-20"), [])

    def test_what_was_taken_off_does_not_count(self):
        self.order("Q1", "2026-01-20", 4)
        self.picked("2026-01-20")
        self.order("Q2", "2026-01-21", 1)
        self.assertEqual(self.picked("2026-01-21"), [("Q2", 1)])

    def test_the_order_placed_first_keeps_it(self):
        self.order("Q2", "2026-01-20", 2, hour=12)
        self.order("Q1", "2026-01-20", 2, hour=9)
        self.assertEqual(self.picked("2026-01-20"), [("Q2", 2)])


if __name__ == "__main__":
    unittest.main()
