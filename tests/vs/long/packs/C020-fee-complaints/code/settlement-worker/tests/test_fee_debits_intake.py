import unittest

from settlement_worker.fee_debits import intake, store


class FeeIntake(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def report(self, part=1):
        return intake.delivery(self.conn, "DL-1", "DF1", part, "utrecht", "2026-01-20", "2026-01-20T10:00:00Z")

    def test_a_report_sent_twice_is_kept_once(self):
        self.assertTrue(self.report())
        self.assertFalse(self.report())
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM deliveries").fetchone()[0], 1)

    def test_no_van_before_the_first(self):
        with self.assertRaises(intake.Refused):
            self.report(part=0)


if __name__ == "__main__":
    unittest.main()
