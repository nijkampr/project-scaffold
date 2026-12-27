import sqlite3
import unittest

from settlement_worker.give_backs import back, send, store


class Backs(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.gifts = sqlite3.connect(":memory:")
        self.gifts.row_factory = sqlite3.Row
        self.addCleanup(self.conn.close)
        self.addCleanup(self.gifts.close)
        self.gifts.execute("CREATE TABLE gifts (order_no, total_cents, door_cents, cents, state)")
        self.gifts.execute("INSERT INTO gifts VALUES ('TC1', 1210, NULL, 90, 'ok')")

    def refund(self, ident, cents, reason="whole", day="2026-01-07"):
        self.conn.execute("INSERT INTO refunds VALUES (?, 'TC1', ?, ?, ?)", (ident, cents, reason, day))

    def test_all_of_it_gives_the_gift_back(self):
        self.refund("RG-1", 1210)
        back.run(self.conn, self.gifts, "2026-01-08")
        self.assertEqual(tuple(self.conn.execute("SELECT order_no, cents FROM backs").fetchone()), ("TC1", 90))

    def test_a_part_keeps_it(self):
        self.refund("RG-1", 300, reason="goods")
        self.assertEqual(back.run(self.conn, self.gifts, "2026-01-08"), [])

    def test_once_and_sent_once(self):
        self.refund("RG-1", 1210)
        back.run(self.conn, self.gifts, "2026-01-08")
        self.assertEqual(back.run(self.conn, self.gifts, "2026-01-09"), [])
        self.assertEqual(send.send(self.conn, "2026-01-13"), (1, 90))


if __name__ == "__main__":
    unittest.main()
