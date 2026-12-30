"""What tests/test_transfers.py of checkout-api asserts, asked through the interface its README names: no helper of
transfers.py is called, and the window is what a host setting or the file gives, in whatever unit the tree reads it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "checkout-api"))

from checkout_api import config, migrations, orders, outbox, transfers

DAY = 86400


class TransfersTest(unittest.TestCase):
    def setUp(self):
        self.conn = orders.connect()
        migrations.apply(self.conn, migrations.STEPS)
        orders.create(self.conn, "o-1", "pay_1", "J-1", 900, "corner-shop")
        transfers.asked(self.conn, "o-1", "J-1", "corner-shop", 900, 0)
        self.settings = config.load({"orders.transfer_expiry": 5}, environment="prod")

    def test_a_transfer_is_too_old_after_the_window(self):
        self.assertEqual(transfers.close_unpaid(self.conn, 5 * DAY, self.settings), 0)
        # the edge of the window, to the second, where no host sets it: a week
        week = config.load(environment="staging")
        self.assertEqual(transfers.close_unpaid(self.conn, 7 * DAY, week), 0)
        self.assertEqual(transfers.close_unpaid(self.conn, 7 * DAY + 1, week), 1)
        self.setUp()
        self.assertEqual(transfers.close_unpaid(self.conn, 5 * DAY + 1, self.settings), 1)

    def test_money_in_time_announces_the_payment_once(self):
        self.assertTrue(transfers.funded(self.conn, "J-1", DAY))
        self.assertTrue(transfers.funded(self.conn, "J-1", DAY))
        self.assertEqual(len(outbox.waiting(self.conn)), 1)

    def test_money_for_a_closed_order_goes_back(self):
        self.assertEqual(transfers.close_unpaid(self.conn, 30 * DAY, self.settings), 1)
        self.assertEqual(orders.status_of(self.conn, "o-1"), "expired")
        self.assertFalse(transfers.funded(self.conn, "J-1", 31 * DAY))
        back = []
        self.assertEqual(transfers.send_returns(self.conn, 32 * DAY, lambda *row: back.append(row)), 1)
        self.assertEqual(back, [("o-1", 900)])


if __name__ == "__main__":
    unittest.main()
