import unittest

from checkout_api.route_plans import breaks, store

DAY = "2026-01-27"


class PlansTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def round(self, ident, driver, legs, leaves="08:00", day=DAY):
        self.conn.execute("INSERT INTO rounds VALUES (?, ?, 'VN-01', ?, ?)", (ident, day, driver, leaves))
        for seq, leg in enumerate(legs, 1):
            self.conn.execute("INSERT INTO stops VALUES (?, ?, ?, 'TV000001', 'delft', ?)",
                              ("%s-%d" % (ident, seq), ident, seq, leg))

    def planned(self):
        return [tuple(row) for row in self.conn.execute("SELECT * FROM breaks ORDER BY round")]

    def test_a_long_round_gets_a_break(self):
        self.round("RD-1", "DR-01", [100, 100, 60, 20])
        breaks.run(self.conn, DAY)
        self.assertEqual(self.planned(), [("RD-1", 3, 30)])

    def test_a_short_one_does_not(self):
        self.round("RD-1", "DR-01", [100, 100, 60])
        self.assertEqual(breaks.run(self.conn, DAY), [])

    def test_twice_is_once(self):
        self.round("RD-1", "DR-01", [200, 100])
        self.assertEqual(breaks.run(self.conn, DAY), ["RD-1"])
        self.assertEqual(breaks.run(self.conn, DAY), [])


if __name__ == "__main__":
    unittest.main()
