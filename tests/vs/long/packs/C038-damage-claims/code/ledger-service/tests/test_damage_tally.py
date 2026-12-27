import unittest

from ledger_service.damage_tally import count, store


class Tally(unittest.TestCase):
    def test_it_goes_on_where_it_stopped(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO pieces VALUES (1, 'DR-1', 'brandts', 2, '2026-01-20')")
        count.run(conn, "2026-01-20")
        conn.execute("INSERT INTO pieces VALUES (2, 'DR-2', 'brandts', 1, '2026-01-27')")
        count.run(conn, "2026-01-27")
        self.assertEqual(conn.execute("SELECT pieces FROM tallies").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
