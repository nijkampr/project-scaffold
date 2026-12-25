import unittest

from ledger_service.weigh_fees import charge, store


class Fees(unittest.TestCase):
    def test_one_fee_for_an_order(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO settled VALUES ('WS-1', 'TW1', 'delft', '2026-01-20')")
        self.assertEqual(charge.run(conn, "2026-01-20", 8), ["TW1"])
        conn.execute("INSERT INTO settled VALUES ('WS-2', 'TW1', 'delft', '2026-01-21')")
        self.assertEqual(charge.run(conn, "2026-01-21", 8), [])


if __name__ == "__main__":
    unittest.main()
