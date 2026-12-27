import unittest

from ledger_service.locker_shares import share, statement, store


class SharesTest(unittest.TestCase):
    def test_half_of_a_fee_once_and_on_the_statement(self):
        conn = store.connect(":memory:")
        self.addCleanup(conn.close)
        conn.execute("INSERT INTO incoming VALUES ('SF-1', 'TL1', 'hoorn', 300, '2026-01-20')")
        share.run(conn, "2026-01-21")
        self.assertEqual(share.run(conn, "2026-01-22"), [])
        self.assertEqual(conn.execute("SELECT cents FROM shares").fetchone()[0], 150)
        self.assertEqual(statement.close(conn, "2026-01-26"), ["SS-hoorn-20260119"])
