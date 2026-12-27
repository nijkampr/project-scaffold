import unittest

from settlement_worker.fuel_statements import build, store


class Test(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def line(self, ident="FL-1", carrier="brandts", day="2026-01-20", cents=200):
        self.conn.execute("INSERT INTO lines VALUES (?, 'FR-1', ?, ?, ?, NULL)", (ident, carrier, day, cents))

    def test_a_statement_sums_the_week_before_a_monday(self):
        self.line()
        self.line("FL-2", cents=100, day="2026-01-24")
        self.assertEqual(build.build(self.conn, "2026-01-26"), ["FS-brandts-20260119"])
        self.assertEqual(self.conn.execute("SELECT cents FROM statements").fetchone()[0], 300)

    def test_a_cap_is_the_most_that_is_sent(self):
        self.conn.execute("INSERT INTO caps VALUES ('brandts', 150)")
        self.line()
        build.build(self.conn, "2026-01-26")
        self.assertEqual(self.conn.execute("SELECT cents FROM statements").fetchone()[0], 150)

    def test_other_days_make_nothing(self):
        self.line()
        self.assertEqual(build.build(self.conn, "2026-01-27"), [])

if __name__ == "__main__":
    unittest.main()
