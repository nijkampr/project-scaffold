import unittest

from checkout_api.slot_bookings import run, store

RATES = {"peak": 395, "day": 295}


class Bookings(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.seq = 0

    def ask(self, kind, request, order="DO-1", day="2026-02-10", hour=10):
        self.seq += 1
        self.conn.execute("INSERT INTO requests VALUES (?, ?, ?, ?, 'delft', '2611', ?, ?, ?)",
                          (self.seq, kind, request, order, day, hour, "2026-02-09T10:00:00Z"))
        run.run(self.conn, RATES)

    def rows(self):
        return [(r["order_no"], r["hour"], r["cents"], r["state"]) for r in self.conn.execute(
            "SELECT * FROM bookings ORDER BY id")]

    def test_an_evening_hour_costs_more(self):
        self.ask("book", "RQ-1", hour=18)
        self.assertEqual(self.rows(), [("DO-1", 18, 395, "booked")])

    def test_a_move_keeps_the_booking(self):
        self.ask("book", "RQ-1", hour=18)
        self.ask("move", "RQ-2", hour=11)
        self.assertEqual(self.rows(), [("DO-1", 11, 295, "booked")])

    def test_the_app_asks_again(self):
        self.ask("book", "RQ-1")
        self.ask("book", "RQ-1")
        self.assertEqual(len(self.rows()), 1)

    def test_a_cancelled_booking(self):
        self.ask("book", "RQ-1")
        self.ask("cancel", "RQ-2")
        self.assertEqual(self.rows(), [("DO-1", 10, 295, "cancelled")])
