import unittest

from ledger_service.fee_statements import store, write


class FeeStatements(unittest.TestCase):
    def test_one_line_for_a_price(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO feed VALUES ('DF1', 'KL1', 495, '2026-01-20')")
        self.assertEqual(write.run(conn, "2026-01-21"), ["DF1"])
        self.assertEqual(write.run(conn, "2026-01-22"), [])


if __name__ == "__main__":
    unittest.main()
