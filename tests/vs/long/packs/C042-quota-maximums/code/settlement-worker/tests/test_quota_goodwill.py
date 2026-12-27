import unittest

from settlement_worker.quota_goodwill import run, store


class GoodwillTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def fact(self, removal, day, house="7", addition="", units=1):
        self.conn.execute("INSERT INTO facts VALUES (?, 'Q1', '3511AA', ?, ?, ?, ?)", (removal, house, addition, units, day))

    def states(self):
        return [r[0] for r in self.conn.execute("SELECT state FROM goodwill ORDER BY removal")]

    def test_one_a_week_for_a_household(self):
        self.fact("QX-1", "2026-01-20")
        self.fact("QX-2", "2026-01-26")
        self.fact("QX-3", "2026-01-27")
        run.run(self.conn, "2026-01-28")
        self.assertEqual(self.states(), ["given", "none", "given"])

    def test_a_unit_given_back_gets_none(self):
        self.fact("QX-1", "2026-01-20", units=-1)
        self.assertEqual(run.run(self.conn, "2026-01-21"), [])

    def test_another_house_has_its_own(self):
        self.fact("QX-1", "2026-01-20")
        self.fact("QX-2", "2026-01-20", house="9")
        self.assertEqual(len(run.run(self.conn, "2026-01-21")), 2)


if __name__ == "__main__":
    unittest.main()
