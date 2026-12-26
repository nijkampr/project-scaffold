import unittest

from settlement_worker.route_waits import pay, store


class WaitsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO vans VALUES ('VN-01', 'maasvracht')")

    def round(self, ident, minutes):
        self.conn.execute("INSERT INTO rounds VALUES (?, '2026-01-21', 'VN-01')", (ident,))
        self.conn.execute("INSERT INTO waits VALUES (?, ?, ?, 'van', '2026-01-21T08:00:00Z')", ("WT-" + ident, ident, minutes))

    def test_the_first_quarter_of_an_hour_is_free(self):
        self.round("RD-1", 15)
        self.round("RD-2", 25)
        pay.run(self.conn, "2026-01-22", 15, 40)
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT round, cents FROM lines")], [("RD-2", 400)])

    def test_once(self):
        self.round("RD-1", 30)
        pay.run(self.conn, "2026-01-22", 15, 40)
        self.assertEqual(pay.run(self.conn, "2026-01-23", 15, 40), [])


if __name__ == "__main__":
    unittest.main()
