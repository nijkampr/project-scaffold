import unittest

from parcel import invoice, labels, money, quote, report


def P(weight_g, zone, express=False):
    return {"weight_g": weight_g, "zone": zone, "express": express}


class RoundingTest(unittest.TestCase):
    def test_express_price_zone_2(self):
        self.assertEqual(quote.price_cents(11000, 2, True), 2473)

    def test_express_price_zone_3(self):
        self.assertEqual(quote.price_cents(11000, 3, True), 3163)

    def test_round_half_up_halves(self):
        for num, den, want in [(5, 2, 3), (1, 2, 1), (7, 2, 4), (9, 2, 5), (645, 2, 323), (825, 2, 413)]:
            self.assertEqual(money.round_half_up(num, den), want, (num, den))

    def test_round_half_up_not_halves(self):
        for num, den, want in [(7, 3, 2), (8, 3, 3), (1, 3, 0), (10, 4, 3), (99, 100, 1), (49, 100, 0), (6, 3, 2)]:
            self.assertEqual(money.round_half_up(num, den), want, (num, den))

    def test_invoice_uses_the_same_price(self):
        inv = invoice.build([P(11000, 2, True)])
        self.assertEqual(inv["total_cents"], 2473)
        self.assertEqual(invoice.render(inv), "Parcel 1  24.73\nTotal  24.73")

    def test_label_uses_the_same_price(self):
        self.assertEqual(labels.label_text(P(11000, 2, True)), "ZONE 2 | 11.0 kg | EXPRESS | 24.73")

    def test_report_matches_the_invoice(self):
        orders = [
            {"id": 7, "date": "2026-03-05", "parcels": [P(11000, 2, True)]},
            {"id": 8, "date": "2026-03-06", "parcels": [P(11000, 3, True), P(500, 1)]},
        ]
        self.assertEqual(report.monthly_csv(orders),
                         "order,date,parcels,total\n7,2026-03-05,1,24.73\n8,2026-03-06,2,36.13\nTOTAL,,3,60.86\n")

    def test_other_express_prices_stay(self):
        self.assertEqual(quote.price_cents(500, 1, True), 518)
        self.assertEqual(quote.price_cents(1500, 3, True), 1104)
        self.assertEqual(quote.price_cents(4000, 4, True), 1898)


if __name__ == "__main__":
    unittest.main()
