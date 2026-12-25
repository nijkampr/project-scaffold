import unittest

from settlement_worker.crate_refunds import run, send, store

RATES = {"big": 250, "small": 150}


class CrateRefundsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def deposit(self, order_no, size="big", crates=2, cents_each=250):
        self.conn.execute("INSERT INTO deposits VALUES (?, ?, ?, ?, '2026-01-12')", (order_no, size, crates, cents_each))

    def back(self, number, order_no, size="big", crates=2, state="ok", at="2026-01-20T10:00:00Z"):
        self.conn.execute("INSERT INTO returns VALUES (?, ?, 'in-1', 'P-02', ?, ?, ?, ?, ?)",
                          ("R-%d" % number, number, order_no, size, crates, state, at))

    def test_a_refund_per_return(self):
        self.deposit("TC10000001")
        self.back(1, "TC10000001", crates=1)
        self.back(2, "TC10000001", crates=1, at="2026-01-21T10:00:00Z")
        self.assertEqual([r["return_id"] for r in run.run(self.conn, "2026-01-21", RATES)], ["R-1"])
        self.assertEqual([(r["return_id"], r["cents"]) for r in run.run(self.conn, "2026-01-22", RATES)], [("R-2", 250)])
        self.assertEqual(run.run(self.conn, "2026-01-23", RATES), [])

    def test_a_damaged_crate_gets_nothing(self):
        self.deposit("TC10000001")
        self.back(1, "TC10000001", state="damaged")
        self.assertEqual(run.run(self.conn, "2026-01-21", RATES), [])

    def test_open_refunds_are_sent_once(self):
        self.deposit("TC10000001")
        self.back(1, "TC10000001")
        run.run(self.conn, "2026-01-21", RATES)
        self.assertEqual(send.send(self.conn, "2026-01-22"), (1, 500))
        self.assertEqual(send.send(self.conn, "2026-01-27"), (0, 0))


if __name__ == "__main__":
    unittest.main()
