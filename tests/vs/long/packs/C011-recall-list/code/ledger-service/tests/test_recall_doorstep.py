import unittest

from ledger_service.recall_doorstep import book, store


class DoorstepTest(unittest.TestCase):
    def test_packs_at_cost_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO articles VALUES ('A-101', 'tomato soup', 140, 8)")
        conn.execute("INSERT INTO taken VALUES ('DS-1', 'TP1', 'A-101', 2, '2026-01-21T10:00:00Z')")
        self.assertEqual((book.run(conn, "2026-01-22"), book.run(conn, "2026-01-23")), (1, 0))
        self.assertEqual(tuple(conn.execute("SELECT packs, cents FROM entries").fetchone()), (2, 280))


if __name__ == "__main__":
    unittest.main()
