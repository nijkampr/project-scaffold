import unittest

from checkout_api.slot_places import run, store


class Places(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO zones VALUES ('2611', 'amersfoort')")
        self.seq = 0

    def send(self, kind, booking, hour=10):
        self.seq += 1
        self.conn.execute("INSERT INTO messages VALUES (?, ?, ?, '2611', '2026-02-10', ?, '2026-02-09T10:00:00Z')",
                          (self.seq, kind, booking, hour))
        run.run(self.conn, "2026-02-09")

    def places(self, hour=10):
        row = self.conn.execute("SELECT places FROM taken WHERE hour = ?", (hour,)).fetchone()
        return row[0] if row else 0

    def test_a_place_that_is_free_again(self):
        self.send("take", "SL-1")
        self.send("release", "SL-1")
        self.assertEqual(self.places(), 0)

    def test_each_booking_takes_a_place(self):
        self.send("take", "SL-1")
        self.send("take", "SL-2")
        self.assertEqual(self.places(), 2)
