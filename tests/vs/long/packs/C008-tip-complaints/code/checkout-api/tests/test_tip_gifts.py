import unittest

from checkout_api.tip_gifts import store, take


def message(number, order="TG1", cents=200, seq=1, at="2026-01-12T10:00:00Z"):
    return {"msg": "TM-%d" % number, "order": order, "cents": cents, "seq": seq, "tapped": at, "at": at, "app": "2.1"}


class Take(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def gifts(self):
        return [tuple(row) for row in self.conn.execute("SELECT order_no, cents FROM gifts ORDER BY order_no")]

    def test_a_tip_and_a_change(self):
        take.take(self.conn, message(1), 2500)
        take.take(self.conn, message(2, cents=500, seq=2), 2500)
        self.assertEqual(self.gifts(), [("TG1", 500)])

    def test_a_tip_taken_back(self):
        take.take(self.conn, message(1), 2500)
        take.take(self.conn, message(2, cents=0, seq=2), 2500)
        self.assertEqual(self.gifts(), [("TG1", 0)])

    def test_a_message_that_comes_twice(self):
        self.assertTrue(take.take(self.conn, message(1), 2500))
        self.assertFalse(take.take(self.conn, message(1), 2500))

    def test_too_much(self):
        self.assertFalse(take.take(self.conn, message(1, cents=2501), 2500))
        self.assertEqual(self.gifts(), [])

    def test_every_message_is_kept(self):
        take.take(self.conn, message(1), 2500)
        take.take(self.conn, message(2, cents=500), 2500)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0], 2)

    def test_each_order_has_its_own_tip(self):
        take.take(self.conn, message(1), 2500)
        take.take(self.conn, message(2, order="TG2", cents=300), 2500)
        self.assertEqual(self.gifts(), [("TG1", 200), ("TG2", 300)])

    def test_the_most_that_is_taken(self):
        self.assertTrue(take.take(self.conn, message(1, cents=2500), 2500))
        self.assertFalse(take.take(self.conn, message(2, cents=-1), 2500))
        self.assertEqual(self.gifts(), [("TG1", 2500)])


if __name__ == "__main__":
    unittest.main()
