import unittest

from ledger_service.bin_accuracy import figures, store


class BinAccuracyTest(unittest.TestCase):
    def test_a_figure_per_hall_and_day(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executemany("INSERT INTO lines VALUES (?, ?, 'A-01', '2026-01-20T22:00:00Z')", [("BC-1", "utr"), ("BC-2", "til")])
        figures.run(conn, "2026-01-21")
        figures.run(conn, "2026-01-22")
        self.assertEqual([tuple(row) for row in conn.execute("SELECT hall, lines FROM figures ORDER BY hall")],
                         [("til", 1), ("utr", 1)])


if __name__ == "__main__":
    unittest.main()
