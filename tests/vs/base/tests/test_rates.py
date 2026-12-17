import unittest

from parcel import rates


class RatesTest(unittest.TestCase):
    def test_band_edges(self):
        self.assertEqual(rates.base_cents(500, 1), 450)
        self.assertEqual(rates.base_cents(501, 1), 520)
        self.assertEqual(rates.base_cents(20000, 4), 3650)

    def test_bad_zone(self):
        with self.assertRaises(ValueError):
            rates.base_cents(100, 5)

    def test_weight_checks(self):
        rates.check_weight(1)
        with self.assertRaises(ValueError):
            rates.check_weight(0)
        with self.assertRaises(rates.TooHeavy):
            rates.check_weight(20001)
        with self.assertRaises(rates.TooHeavy):
            rates.check_weight(12001, express=True)


if __name__ == "__main__":
    unittest.main()
