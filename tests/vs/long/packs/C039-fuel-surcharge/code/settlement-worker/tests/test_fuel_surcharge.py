import unittest

from settlement_worker.fuel_surcharge import run, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def setup_week(self, milli=1650):
        self.conn.execute("INSERT INTO contracts VALUES ('C-1', 'brandts', '2025-01-01')")
        self.conn.executemany("INSERT INTO bands VALUES ('C-1', ?, ?)", [(1600, 0), (1700, 4), (9999, 8)])
        self.conn.execute("INSERT INTO prices VALUES ('2026-01-19', ?)", (milli,))

    def round(self, ident="FR-1", day="2026-01-20", km=50):
        self.conn.execute("INSERT INTO rounds VALUES (?, ?, 'utrecht', 'FV-101', 'brandts', ?)", (ident, day, km))

    def test_a_line_is_the_distance_times_the_rate_of_the_week(self):
        self.setup_week()
        self.round()
        self.assertEqual(run.run(self.conn, "2026-01-21"), ["FL-1"])
        self.assertEqual(self.conn.execute("SELECT cents FROM lines").fetchone()[0], 200)

    def test_a_round_is_priced_once(self):
        self.setup_week()
        self.round()
        run.run(self.conn, "2026-01-21")
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

if __name__ == "__main__":
    unittest.main()
