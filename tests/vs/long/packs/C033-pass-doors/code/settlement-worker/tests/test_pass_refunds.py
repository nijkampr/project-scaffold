import unittest

from settlement_worker.pass_refunds import run, send, store


class PassRefundsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def paid(self, ident="CH-1", start="2026-01-01", end="2026-01-30", cents=799):
        self.conn.execute("INSERT INTO charges VALUES (?, 'PS-1', ?, ?, ?, ?)", (ident, start, end, cents, start))

    def test_the_days_after_the_cancel_go_back(self):
        self.paid()
        run.cancel(self.conn, "PS-1", "2026-01-20")
        self.assertEqual(run.run(self.conn, "2026-01-21"), [("CH-1", 799 * 10 // 30)])
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

    def test_open_refunds_are_sent_once(self):
        self.paid()
        run.cancel(self.conn, "PS-1", "2026-01-20")
        run.run(self.conn, "2026-01-21")
        self.assertEqual(send.send(self.conn, "2026-01-22"), (1, 266))
        self.assertEqual(send.send(self.conn, "2026-01-23"), (0, 0))


if __name__ == "__main__":
    unittest.main()
