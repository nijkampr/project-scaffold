import unittest

from parcel import invoice, labels, quote


def P(weight_g, zone, express=False):
    return {"weight_g": weight_g, "zone": zone, "express": express}


def lines(order):
    return [(x["desc"], x["cents"]) for x in invoice.build(order)["lines"]]


class DiscountTest(unittest.TestCase):
    def test_two_parcels_no_discount(self):
        inv = invoice.build([P(10000, 1), P(10000, 1)])
        self.assertEqual(lines([P(10000, 1), P(10000, 1)]), [("Parcel 1", 1250), ("Parcel 2", 1250)])
        self.assertEqual(inv["total_cents"], 2500)

    def test_third_parcel_discounted(self):
        order = [P(500, 1), P(500, 1), P(10000, 1)]
        self.assertEqual(lines(order), [("Parcel 1", 450), ("Parcel 2", 450), ("Parcel 3", 1250), ("Discount parcel 3", -188)])
        self.assertEqual(invoice.build(order)["total_cents"], 1962)

    def test_every_parcel_after_the_third(self):
        order = [P(500, 1), P(500, 1), P(500, 1), P(10000, 1)]
        self.assertEqual(lines(order), [
            ("Parcel 1", 450), ("Parcel 2", 450), ("Parcel 3", 450), ("Discount parcel 3", -50),
            ("Parcel 4", 1250), ("Discount parcel 4", -188)])
        self.assertEqual(invoice.build(order)["total_cents"], 2362)

    def test_counts_in_listed_order(self):
        order = [P(10000, 1), P(500, 1), P(500, 1)]
        self.assertEqual(lines(order), [("Parcel 1", 1250), ("Parcel 2", 450), ("Parcel 3", 450), ("Discount parcel 3", -50)])

    def test_half_cent_rounds_up(self):
        order = [P(500, 1), P(500, 1), P(15000, 2)]
        self.assertEqual(lines(order)[-1], ("Discount parcel 3", -323))

    def test_discount_is_on_the_express_price(self):
        order = [P(500, 1), P(500, 1), P(1500, 3, True)]
        self.assertEqual(quote.price_cents(1500, 3, True), 1104)
        self.assertEqual(lines(order)[-2:], [("Parcel 3", 1104), ("Discount parcel 3", -166)])

    def test_minimum_charge_limits_the_discount(self):
        order = [P(500, 1), P(500, 1), P(500, 1)]
        self.assertEqual(lines(order)[-1], ("Discount parcel 3", -50))
        self.assertEqual(invoice.build(order)["total_cents"], 450 * 3 - 50)

    def test_discount_line_follows_its_parcel(self):
        order = [P(500, 1), P(500, 1), P(10000, 1), P(500, 1)]
        descs = [d for d, _ in lines(order)]
        self.assertEqual(descs, ["Parcel 1", "Parcel 2", "Parcel 3", "Discount parcel 3", "Parcel 4", "Discount parcel 4"])

    def test_total_is_the_sum_of_the_lines(self):
        inv = invoice.build([P(500, 1), P(1500, 3, True), P(15000, 2), P(10000, 4), P(500, 1)])
        self.assertEqual(inv["total_cents"], sum(x["cents"] for x in inv["lines"]))
        self.assertTrue(any(x["cents"] < 0 for x in inv["lines"]))

    def test_render_shows_the_discount(self):
        inv = invoice.build([P(500, 1), P(500, 1), P(10000, 1)])
        self.assertEqual(invoice.render(inv), "Parcel 1  4.50\nParcel 2  4.50\nParcel 3  12.50\nDiscount parcel 3  -1.88\nTotal  19.62")

    def test_label_and_quote_show_the_full_price(self):
        self.assertEqual(quote.price_cents(10000, 1), 1250)
        self.assertEqual(labels.label_text(P(10000, 1)), "ZONE 1 | 10.0 kg | STANDARD | 12.50")


if __name__ == "__main__":
    unittest.main()
