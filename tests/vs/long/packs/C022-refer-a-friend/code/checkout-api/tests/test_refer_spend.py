import unittest

from checkout_api.refer_spend import apply, store


class ReferSpendTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def message(self, order, ticked=True, grant="GR-1"):
        return {"order": order, "account": "K-1", "grant": grant, "cents": 750, "day": "2026-01-20", "ticked": ticked}

    def test_once(self):
        self.assertEqual(apply.apply(self.conn, self.message("TR1")), 750)
        self.assertEqual(apply.apply(self.conn, self.message("TR2")), 0)

    def test_nothing_without_asking(self):
        self.assertEqual(apply.apply(self.conn, self.message("TR1", ticked=False)), 0)
