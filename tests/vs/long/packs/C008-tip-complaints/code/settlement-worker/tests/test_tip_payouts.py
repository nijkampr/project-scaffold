import unittest

from settlement_worker.tip_payouts import run, send, store


class Payouts(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def order(self, order, cents=200, day="2026-01-12", driver="DR-101"):
        with self.conn:
            self.conn.execute("INSERT INTO orders VALUES (?, ?, 'veldhof', ?, ?)", (order, driver, cents, day))

    def lines(self):
        return [tuple(row) for row in self.conn.execute("SELECT order_no, driver, cents, state FROM lines ORDER BY id")]

    def test_a_line_for_a_tip(self):
        self.order("TG1")
        self.order("TG2", cents=0)
        run.run(self.conn, "2026-01-30")
        self.assertEqual(self.lines(), [("TG1", "DR-101", 200, "open")])

    def test_one_line_for_an_order(self):
        self.order("TG1")
        run.run(self.conn, "2026-01-30")
        self.assertEqual(run.run(self.conn, "2026-01-31"), [])

    def test_the_transfer(self):
        self.order("TG1")
        run.run(self.conn, "2026-01-30")
        self.assertEqual(send.send(self.conn, "2026-02-04"), 1)
        self.assertEqual(self.lines()[0][3], "sent")

    def test_nothing_for_an_order_of_today(self):
        self.order("TG1", day="2026-01-30")
        self.assertEqual(run.run(self.conn, "2026-01-30"), [])

    def test_a_line_has_the_carrier_of_the_order(self):
        self.order("TG1")
        run.run(self.conn, "2026-01-30")
        self.assertEqual(self.conn.execute("SELECT carrier FROM lines").fetchone()[0], "veldhof")

    def test_a_line_goes_out_once(self):
        self.order("TG1")
        run.run(self.conn, "2026-01-30")
        send.send(self.conn, "2026-02-04")
        self.assertEqual(send.send(self.conn, "2026-02-11"), 0)

    def test_the_numbers_go_on(self):
        self.order("TG1")
        self.order("TG2")
        self.assertEqual(run.run(self.conn, "2026-01-30"), ["TL-1", "TL-2"])


if __name__ == "__main__":
    unittest.main()
