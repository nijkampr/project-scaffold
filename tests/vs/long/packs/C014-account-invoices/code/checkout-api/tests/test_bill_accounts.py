import unittest

from checkout_api.bill_accounts import opening, store


class BillAccounts(unittest.TestCase):
    def test_the_invoice_day_is_the_day_it_was_opened(self):
        conn = store.connect(":memory:")
        self.assertEqual(opening.run(conn, "BA-1", "Kantoor", "office", "2026-01-12"), 12)
        self.assertEqual(opening.run(conn, "BA-2", "Eethuis", "restaurant", "2026-01-31"), 28)


if __name__ == "__main__":
    unittest.main()
