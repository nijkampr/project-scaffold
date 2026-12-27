import unittest

from settlement_worker.quota_refunds import run, send, store


class RefundsTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO prices VALUES ('P-1001', 'Sunflower oil 1 l', 319, 0)")

    def fact(self, removal, units, day="2026-01-20", product="P-1001"):
        self.conn.execute("INSERT INTO facts VALUES (?, 'Q1', ?, 'Sunflower oil 1 l', ?, ?)", (removal, product, units, day))

    def cents(self):
        return [r[0] for r in self.conn.execute("SELECT cents FROM refunds ORDER BY id")]

    def test_units_times_the_price(self):
        self.fact("QX-1", 2)
        run.run(self.conn, "2026-01-21")
        self.assertEqual(self.cents(), [638])

    def test_a_unit_given_back_is_taken_again(self):
        self.fact("QX-1", -1)
        run.run(self.conn, "2026-01-21")
        self.assertEqual(self.cents(), [-319])

    def test_one_refund_for_a_removal(self):
        self.fact("QX-1", 1)
        run.run(self.conn, "2026-01-21")
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

    def test_open_refunds_are_sent_once(self):
        self.fact("QX-1", 1)
        run.run(self.conn, "2026-01-21")
        self.assertEqual([send.send(self.conn, "2026-01-22"), send.send(self.conn, "2026-01-27")], [(1, 319), (0, 0)])


if __name__ == "__main__":
    unittest.main()
