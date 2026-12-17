import unittest

from parcel import invoice


class InvoiceTest(unittest.TestCase):
    def test_lines_and_total(self):
        inv = invoice.build([{"weight_g": 500, "zone": 1}, {"weight_g": 1500, "zone": 3}])
        self.assertEqual(inv["lines"], [{"desc": "Parcel 1", "cents": 450}, {"desc": "Parcel 2", "cents": 960}])
        self.assertEqual(inv["total_cents"], 1410)

    def test_render(self):
        inv = invoice.build([{"weight_g": 500, "zone": 1}])
        self.assertEqual(invoice.render(inv), "Parcel 1  4.50\nTotal  4.50")


if __name__ == "__main__":
    unittest.main()
