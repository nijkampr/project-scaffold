import unittest

from checkout_api.deal_vouchers import store, take


class DealVouchersTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO vouchers VALUES ('V-1', 500, 'open', NULL, NULL)")

    def ask(self, order, goods=3000):
        return take.ask(self.conn, order, "V-1", goods, "2026-01-20T10:00:00Z", "2026-01-21", 2500)

    def test_a_code_from_the_minimum_on(self):
        self.assertEqual(self.ask("NW1", 2499), 0)
        self.assertEqual(self.ask("NW1", 2500), 500)

    def test_a_code_that_is_not_there(self):
        self.assertEqual(take.ask(self.conn, "NW1", "V-9", 3000, "2026-01-20T10:00:00Z", "2026-01-21", 2500), 0)

    def test_a_paid_order_spends_it(self):
        self.ask("NW1")
        take.charge(self.conn, "2026-01-21")
        self.assertEqual(self.ask("NW2"), 0)
