import unittest

from ledger_service.wait_books import book, statement, store


class Books(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def hand_in(self, ref, kind="credit", account="delft", cents=500):
        book.hand_in(self.conn, {"ref": ref, "kind": kind, "account": account, "cents": cents, "day": "2026-01-20"})

    def test_a_shop_pays_and_a_carrier_owes(self):
        self.hand_in("WC-1")
        self.hand_in("HC-1", "charge", "brandts", 350)
        book.run(self.conn, "2026-01-21")
        self.assertEqual([tuple(r) for r in self.conn.execute("SELECT ref, cents FROM entries ORDER BY ref")],
                         [("HC-1", 350), ("WC-1", -500)])

    def test_a_statement_per_account(self):
        self.hand_in("WC-1")
        book.run(self.conn, "2026-01-21")
        self.assertEqual(len(statement.close(self.conn, "2026-01-26")), 1)
