import unittest

from settlement_worker.staff_pantry import run, store


class StaffPantryTest(unittest.TestCase):
    def test_what_came_back_goes_back_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO orders VALUES ('TP1', 'assen', 5000, 5000, '2026-01-20')")
        conn.execute("INSERT INTO returns VALUES ('PR-1', 'TP1', 2, 700, '2026-01-20T15:00:00Z')")
        self.assertEqual(run.run(conn, "2026-01-21"), 1)
        self.assertEqual(run.run(conn, "2026-01-22"), 0)


if __name__ == "__main__":
    unittest.main()
