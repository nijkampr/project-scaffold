import unittest

from ledger_service.loyal_letters import send, store


class LoyalLettersTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def move(self, ref, points, day="2026-01-12", account="LA-1"):
        send.take(self.conn, {"ref": ref, "account": account, "kind": "order", "points": points, "day": day})

    def test_one_letter_per_account_and_month(self):
        self.move("GR-1", 30)
        self.move("SP-1", -10)
        self.assertEqual(len(send.run(self.conn, "2026-01-21")), 1)
        self.move("GR-2", 30, day="2026-01-21")
        self.assertEqual(send.run(self.conn, "2026-01-22"), [])
        self.assertEqual(len(send.run(self.conn, "2026-02-01")), 1)
        self.assertEqual([r["points"] for r in self.conn.execute("SELECT points FROM letters ORDER BY id")], [20, 50])


if __name__ == "__main__":
    unittest.main()
