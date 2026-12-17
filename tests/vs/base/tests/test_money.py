import unittest

from parcel import money


class MoneyTest(unittest.TestCase):
    def test_round_half_up(self):
        self.assertEqual(money.round_half_up(3, 2), 2)
        self.assertEqual(money.round_half_up(7, 3), 2)
        self.assertEqual(money.round_half_up(1, 3), 0)
        self.assertEqual(money.round_half_up(10, 2), 5)

    def test_fmt(self):
        self.assertEqual(money.fmt(1234), "12.34")
        self.assertEqual(money.fmt(5), "0.05")
        self.assertEqual(money.fmt(-5), "-0.05")
        self.assertEqual(money.fmt(0), "0.00")


if __name__ == "__main__":
    unittest.main()
