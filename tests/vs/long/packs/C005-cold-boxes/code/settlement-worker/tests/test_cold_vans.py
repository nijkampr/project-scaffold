import unittest

from settlement_worker.cold_vans import judge, store


class ColdVans(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def tearDown(self):
        self.conn.close()

    def minutes(self, many):
        self.conn.executemany("INSERT INTO readings VALUES (?, 'V-1', 95, ?)",
                              [("VR-%d" % n, "2026-01-20T08:%02d:00Z" % n) for n in range(many)])

    def test_a_van_that_was_warm(self):
        self.minutes(40)
        self.assertEqual(judge.run(self.conn, "2026-01-20", 80), ["V-1"])

    def test_a_van_that_was_open_for_a_while(self):
        self.minutes(12)
        self.assertEqual(judge.run(self.conn, "2026-01-20", 80), [])


if __name__ == "__main__":
    unittest.main()
