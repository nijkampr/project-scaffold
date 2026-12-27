import unittest

from checkout_api.fee_hints import send, store


class FeeHints(unittest.TestCase):
    def test_one_mail_to_who_is_just_short(self):
        conn = store.connect(":memory:")
        for order_no, goods in (("DF1", 3700), ("DF2", 1000), ("DF3", 4100)):
            conn.execute("INSERT INTO baskets VALUES (?, 'KL1', 'day', ?, 0, '2026-01-25')", (order_no, goods))
        self.assertEqual(send.run(conn, "2026-01-20", 4000), ["DF1"])
        self.assertEqual(send.run(conn, "2026-01-20", 4000), [])
