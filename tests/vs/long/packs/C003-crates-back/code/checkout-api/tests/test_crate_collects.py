import unittest

from checkout_api.crate_collects import book, close, stops, store

DAY = "2026-01-27"


class CollectionsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def booked(self, *doors):
        return [book.book(self.conn, "TH%06d" % n, door, "N-1", DAY, 2, "2026-01-25T10:00:00Z") for n, door in enumerate(doors)]

    def stop(self, seq, door, result="done"):
        return stops.take(self.conn, {"msg": "m-%d" % seq, "route": "N-1", "day": DAY, "seq": seq, "door": door,
                                      "result": result, "at": DAY + "T11:00:00Z"})

    def states(self):
        return [r[0] for r in self.conn.execute("SELECT state FROM bookings ORDER BY id")]

    def test_a_stop_gives_the_booking_its_state(self):
        self.booked("3511AA-1", "3511AA-9")
        self.stop(1, "3511AA-1")
        self.stop(2, "3511AA-9", "nobody")
        self.assertEqual(self.states(), ["done", "nobody"])

    def test_a_message_that_comes_twice(self):
        first, _ = self.booked("3511AA-1", "3511AA-9")
        self.assertEqual([self.stop(1, "3511AA-1"), self.stop(1, "3511AA-1")], [first, None])

    def test_a_booking_that_is_moved(self):
        first, _ = self.booked("3511AA-1", "3511AA-9")
        second = book.move(self.conn, first, "2026-01-29", "N-1", "2026-01-26T10:00:00Z")
        self.assertEqual([r["id"] for r in stops.listed(self.conn, "N-1", "2026-01-29")], [second])
        self.assertEqual(self.states(), ["moved", "booked", "booked"])

    def test_who_was_not_visited_gets_a_voucher(self):
        _, second = self.booked("3511AA-1", "3511AA-9")
        self.stop(1, "3511AA-1")
        self.assertEqual(close.run(self.conn, DAY), [second])
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT booking, cents, state FROM vouchers")], [(second, 500, "open")])
        self.assertEqual(close.run(self.conn, DAY), [])


if __name__ == "__main__":
    unittest.main()
