import unittest

from ledger_service.match_counts import count, store


class MatchCounts(unittest.TestCase):
    def test_every_line_that_was_shown_counts(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO ours VALUES ('GA-1', 200)")
        for number, cents in ((1, 150), (2, 170), (3, 210)):
            conn.execute("INSERT INTO shown VALUES (?, 'veemarkt', '2026-01-20', 'GA-1', ?)", (number, cents))
        count.run(conn, "2026-01-21")
        self.assertEqual(conn.execute("SELECT cheaper FROM counts").fetchone()[0], 2)
