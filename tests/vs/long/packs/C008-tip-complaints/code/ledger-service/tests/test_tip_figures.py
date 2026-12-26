import unittest

from ledger_service.tip_figures import count, store


class Figures(unittest.TestCase):
    def test_two_visits_for_one_order(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        with conn:
            conn.executemany("INSERT INTO arrivals VALUES (?, 'TG1', 'veldhof', ?)",
                             [(1, "2026-01-27T10:00:00Z"), (2, "2026-01-27T16:00:00Z")])
        self.assertEqual(count.run(conn, "2026-01-27"), 2)
        self.assertEqual(count.run(conn, "2026-01-28"), 0)
        self.assertEqual(conn.execute("SELECT handovers FROM counts").fetchone()[0], 2)

    def test_what_comes_later_is_added(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        with conn:
            conn.execute("INSERT INTO arrivals VALUES (1, 'TG1', 'veldhof', '2026-01-27T10:00:00Z')")
        count.run(conn, "2026-01-27")
        with conn:
            conn.execute("INSERT INTO arrivals VALUES (2, 'TG2', 'brandts', '2026-01-28T09:00:00Z')")
        self.assertEqual(count.run(conn, "2026-01-28"), 1)
        self.assertEqual([tuple(row) for row in conn.execute("SELECT day, handovers FROM counts ORDER BY day")],
                         [("2026-01-27", 1), ("2026-01-28", 1)])


if __name__ == "__main__":
    unittest.main()
