import unittest

from settlement_worker.bill_cards import store, take


class BillCards(unittest.TestCase):
    def test_a_line_is_taken_once(self):
        conn = store.connect(":memory:")
        for _ in range(2):
            conn.execute("INSERT INTO card_inbox VALUES ('cp-1', 1, 'PP1', 'INV-1', 500, '2026-01-05')")
            take.run(conn, "2026-01-05")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM receipts").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
