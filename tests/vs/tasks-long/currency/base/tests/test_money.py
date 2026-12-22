import unittest

from shop import fx, money


class MoneyTests(unittest.TestCase):

    def test_parse_and_format(self):
        self.assertEqual(money.parse_amount("12.5"), 1250)
        self.assertEqual(money.format_amount(123456), "EUR 1234.56")
        self.assertEqual(money.format_amount(-5), "EUR -0.05")

    def test_percent_rounds_half_up(self):
        self.assertEqual(money.percent_of(50, 2100), 11)

    def test_conversion(self):
        self.assertEqual(fx.from_shop(10, 1150000), 12)
        self.assertEqual(fx.to_shop(1100, 1100000), 1000)
