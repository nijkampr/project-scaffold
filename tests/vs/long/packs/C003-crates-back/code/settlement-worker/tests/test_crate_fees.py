import unittest

from settlement_worker.crate_fees import charge, collect, store


class FeesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def booking(self, ident, state="booked", made_on="2026-01-25"):
        self.conn.execute("INSERT INTO bookings VALUES (?, 'TH000001', ?, NULL, ?)", (ident, state, made_on))

    def test_a_booking_is_charged_once(self):
        self.booking("CB-1")
        self.booking("CB-2", made_on="2026-01-26")
        self.assertEqual(len(charge.run(self.conn, "2026-01-26")), 1)
        self.assertEqual(len(charge.run(self.conn, "2026-01-27")), 1)
        self.assertEqual(charge.run(self.conn, "2026-01-28"), [])

    def test_a_collection_that_was_moved_is_paid_once(self):
        self.booking("CB-1")
        charge.run(self.conn, "2026-01-26")
        self.conn.execute("UPDATE bookings SET state = 'moved'")
        self.conn.execute("INSERT INTO bookings VALUES ('CB-2', 'TH000001', 'booked', 'CB-1', '2026-01-26')")
        self.assertEqual(charge.run(self.conn, "2026-01-27"), [])

    def test_a_cancelled_booking_costs_nothing(self):
        self.booking("CB-1", state="cancelled")
        self.assertEqual(charge.run(self.conn, "2026-01-26"), [])

    def test_the_open_charges_are_collected_once(self):
        self.booking("CB-1")
        charge.run(self.conn, "2026-01-26")
        self.assertEqual([collect.run(self.conn, "2026-01-28"), collect.run(self.conn, "2026-02-04")], [1, 0])


if __name__ == "__main__":
    unittest.main()
