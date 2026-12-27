import unittest

from ledger_service.quota_usage import count, store


class UsageTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def test_flats_of_one_building_are_one_building(self):
        for n, addition in enumerate(("1", "2")):
            self.conn.execute("INSERT INTO facts VALUES (?, 'utrecht', '3511AA', '7', ?, 'P-1001', 2, '2026-01-20')",
                              ("Q%d" % n, addition))
        count.run(self.conn, "2026-01-20")
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT units, buildings FROM counts")], [(4, 1)])


if __name__ == "__main__":
    unittest.main()
