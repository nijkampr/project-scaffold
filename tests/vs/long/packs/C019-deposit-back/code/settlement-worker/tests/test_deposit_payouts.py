import unittest

from settlement_worker.deposit_payouts import run, send, store

RATES = {"bottle": 25, "glass": 15}


class DepositPayoutsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def handin(self, ident, order_no="DG100001", customer="KL-000001", kind="bottle", count=4, state="taken",
               at="2026-01-20T10:00:00Z"):
        self.conn.execute("INSERT OR IGNORE INTO orders VALUES (?, ?)", (order_no, customer))
        self.conn.execute("INSERT INTO handins VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (ident, "EM-" + ident, order_no, customer, kind, count, state, at))

    def test_a_payout_per_hand_in(self):
        self.handin("HI-1")
        self.handin("HI-2", kind="glass", count=2)
        self.assertEqual([r["cents"] for r in run.run(self.conn, "2026-01-21", RATES)], [100, 30])
        self.assertEqual(run.run(self.conn, "2026-01-22", RATES), [])

    def test_void_and_by_hand_get_nothing(self):
        self.handin("HI-1", state="void")
        self.handin("HI-2")
        self.conn.execute("INSERT INTO by_hand VALUES ('HI-2', 100, 'Sanne de Wit', '2026-01-20')")
        self.assertEqual(run.run(self.conn, "2026-01-21", RATES), [])

    def test_open_payouts_are_sent_once(self):
        self.handin("HI-1")
        run.run(self.conn, "2026-01-21", RATES)
        self.assertEqual(send.send(self.conn, "2026-01-22"), (1, 100))
        self.assertEqual(send.send(self.conn, "2026-01-26"), (0, 0))

if __name__ == "__main__":
    unittest.main()
