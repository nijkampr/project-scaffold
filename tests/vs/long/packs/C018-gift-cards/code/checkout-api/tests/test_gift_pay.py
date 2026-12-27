import unittest

from checkout_api.gift_pay import inbox, store

AT = "2026-01-20T10:00:00Z"


class GiftPayTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        inbox.take(self.conn, {"kind": "sold", "card": "GC-001234", "seller": "web", "cents": 5000, "at": AT})

    def pay(self, msg="PM-1", cents=1500, code="GC-001234", order="TG100001"):
        return inbox.take(self.conn, {"kind": "pay", "msg": msg, "order": order, "code": code, "cents": cents, "at": AT})

    def test_a_payment_leaves_the_card_at_once(self):
        self.assertEqual(self.pay(), "GC-001234")
        self.assertEqual(store.balance(self.conn, "GC-001234"), 3500)

    def test_a_message_that_comes_twice_takes_once(self):
        self.pay()
        self.assertIsNone(self.pay())
        self.assertEqual(store.balance(self.conn, "GC-001234"), 3500)

    def test_no_more_than_the_card_has(self):
        self.assertIsNone(self.pay(cents=5001))
        self.assertEqual(store.balance(self.conn, "GC-001234"), 5000)


if __name__ == "__main__":
    unittest.main()
