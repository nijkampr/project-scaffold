import unittest

from ledger_service.fee_books import intake, store


class FeeIntake(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def test_a_msg_is_kept_once(self):
        self.assertTrue(intake.take(self.conn, "M-1", "CF-1", "DF1", "charge", 495, "2026-01-20"))
        self.assertFalse(intake.take(self.conn, "M-1", "CF-1", "DF1", "charge", 495, "2026-01-20"))

    def test_what_is_no_charge_and_no_credit_is_refused(self):
        with self.assertRaises(intake.Refused):
            intake.take(self.conn, "M-1", "CF-1", "DF1", "fine", 495, "2026-01-20")

    def test_an_amount_below_one_cent_is_refused(self):
        with self.assertRaises(intake.Refused):
            intake.take(self.conn, "M-1", "CF-1", "DF1", "charge", 0, "2026-01-20")


if __name__ == "__main__":
    unittest.main()
