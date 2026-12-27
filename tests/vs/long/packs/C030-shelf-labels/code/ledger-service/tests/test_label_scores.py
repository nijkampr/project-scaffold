import unittest

from ledger_service.label_scores import count, store


class RadioFiguresTest(unittest.TestCase):
    def test_a_day_is_counted_once(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executemany("INSERT INTO feed VALUES (?, 'leiden', '2026-01-19')", [("LM-1",), ("LM-2",)])
        self.assertEqual(count.run(conn, "2026-01-20"), 1)
        self.assertEqual(count.run(conn, "2026-01-21"), 0)
        self.assertEqual(conn.execute("SELECT messages FROM scores").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
