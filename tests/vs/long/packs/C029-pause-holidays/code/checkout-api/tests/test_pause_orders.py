import unittest

from checkout_api.pause_orders import run, store
from checkout_api.pause_requests import store as requests


class PauseOrders(unittest.TestCase):
    def setUp(self):
        self.conn, self.pauses = store.connect(":memory:"), requests.connect(":memory:")
        self.conn.execute("INSERT INTO standing VALUES ('C-1', 'breda', 'utrecht', 2, 10)")  # Wednesdays

    def states(self):
        return [tuple(row) for row in self.conn.execute("SELECT day, state FROM orders ORDER BY day")]

    def test_an_order_before_its_day(self):
        run.run(self.conn, self.pauses, "2026-02-02")
        self.assertEqual(self.states(), [("2026-02-04", "made")])

    def test_none_while_away(self):
        self.pauses.execute("INSERT INTO pauses VALUES ('PS-1', 'C-1', '2026-02-04', '2026-02-04', 'on', 'x', 'x')")
        run.run(self.conn, self.pauses, "2026-02-02")
        self.assertEqual(self.states(), [])

    def test_one_that_is_paused_late_is_dropped(self):
        run.run(self.conn, self.pauses, "2026-02-02")
        self.pauses.execute("INSERT INTO pauses VALUES ('PS-1', 'C-1', '2026-02-03', '2026-02-09', 'on', 'x', 'x')")
        run.run(self.conn, self.pauses, "2026-02-03")
        self.assertEqual(self.states(), [("2026-02-04", "dropped")])


if __name__ == "__main__":
    unittest.main()
