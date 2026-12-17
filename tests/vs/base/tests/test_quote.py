import unittest

from parcel import quote


class QuoteTest(unittest.TestCase):
    def test_standard(self):
        self.assertEqual(quote.price_cents(500, 1), 450)
        self.assertEqual(quote.price_cents(1500, 3), 960)

    def test_express_adds_fifteen_percent(self):
        self.assertEqual(quote.price_cents(1500, 3, express=True), 960 + 144)
        self.assertEqual(quote.price_cents(500, 1, express=True), 450 + 68)

    def test_too_heavy(self):
        with self.assertRaises(ValueError):
            quote.price_cents(20001, 1)


if __name__ == "__main__":
    unittest.main()
