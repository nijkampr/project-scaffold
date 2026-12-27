import unittest

from settlement_worker.bag_levy import run, store, take


class BagLevyTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def packed(self, order, paper, cool=0, at="2026-01-20T08:00:00Z"):
        take.take(self.conn, {"type": "packed", "order": order, "hall": "utr", "bags": {"paper": paper, "cool": cool}, "at": at})

    def test_a_day_is_filed_once(self):
        self.packed("BG1000001", 2, cool=1)
        take.take(self.conn, {"type": "delivered", "order": "BG1000001", "at": "2026-01-20T11:00:00Z"})
        self.assertEqual(run.run(self.conn, "2026-01-21", 15), ["2026-01-20"])
        self.assertEqual(run.run(self.conn, "2026-01-22", 15), [])
        self.assertEqual(run.send(self.conn, "2026-01-26"), (2, 30))

    def test_a_list_that_comes_twice_counts_once(self):
        self.packed("BG1000001", 2)
        self.packed("BG1000001", 2)
        take.take(self.conn, {"type": "delivered", "order": "BG1000001", "at": "2026-01-20T11:00:00Z"})
        run.run(self.conn, "2026-01-21", 15)
        self.assertEqual(self.conn.execute("SELECT bags FROM days").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
