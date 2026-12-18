import unittest

from tally import money


class MoneyTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual([money.parse_cents(t) for t in ("12", "12.5", "0.125", " 3,5 ")], [1200, 1250, 13, 350])

    def test_refuses(self):
        for bad in ("", "-1", "abc", "1,234.5"):
            with self.assertRaises(ValueError):
                money.parse_cents(bad)


if __name__ == "__main__":
    unittest.main()
