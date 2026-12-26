import unittest

from settlement_worker.takeback_refunds import run, send, store

class RefundsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def line(self, order, cents, pieces=1, sku="A-101"):
        self.conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, '2026-01-20')", (order, sku, cents, pieces))

    def handed(self, ident, order, qty=1, sku="A-101"):
        self.conn.execute("INSERT INTO handbacks VALUES (?, ?, ?, ?, 'damaged', '2026-01-20', '2026-01-20T11:00:00Z', "
                          "'taken')", (ident, order, sku, qty))

    def cents(self):
        return [r[0] for r in self.conn.execute("SELECT cents FROM refunds ORDER BY id")]

    def test_one_refund_for_each(self):
        self.line("OR1", 220)
        self.handed("GB-1", "OR1", 2)
        self.assertEqual(len(run.run(self.conn, "2026-01-21")), 1)
        self.assertEqual(run.run(self.conn, "2026-01-21"), [])
        self.assertEqual(self.cents(), [440])

    def test_open_refunds_are_sent_once(self):
        self.line("OR1", 220)
        self.handed("GB-1", "OR1")
        run.run(self.conn, "2026-01-21")
        self.assertEqual(len(send.send(self.conn, "2026-01-22")), 1)
        self.assertEqual(send.send(self.conn, "2026-01-26"), [])


if __name__ == "__main__":
    unittest.main()
