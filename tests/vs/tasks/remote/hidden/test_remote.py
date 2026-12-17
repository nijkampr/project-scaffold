import contextlib
import io
import unittest

from parcel import cli, invoice, labels, quote, report


def P(weight_g, zone, express=False):
    return {"weight_g": weight_g, "zone": zone, "express": express}


def run_cli(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = cli.main(argv)
    return rc, out.getvalue()


class RemoteTest(unittest.TestCase):
    def test_zone_4_pays_the_surcharge(self):
        self.assertEqual(quote.price_cents(1500, 4), 1550)
        self.assertEqual(quote.price_cents(500, 4), 1150)
        self.assertEqual(quote.price_cents(20000, 4), 3950)

    def test_zones_1_to_3_pay_nothing_extra(self):
        self.assertEqual(quote.price_cents(1500, 1), 650)
        self.assertEqual(quote.price_cents(1500, 2), 760)
        self.assertEqual(quote.price_cents(1500, 3), 960)

    def test_express_percent_is_on_the_shipping_price_only(self):
        self.assertEqual(quote.price_cents(1500, 4, True), 1250 + 188 + 300)
        self.assertEqual(quote.price_cents(11000, 4, True), 3650 + 548 + 300)

    def test_invoice_includes_the_surcharge(self):
        inv = invoice.build([P(1500, 4), P(500, 1)])
        self.assertEqual([x["cents"] for x in inv["lines"]], [1550, 450])
        self.assertEqual(inv["total_cents"], 2000)

    def test_report_includes_the_surcharge(self):
        orders = [{"id": 3, "date": "2026-04-01", "parcels": [P(1500, 4), P(1500, 4, True)]}]
        self.assertEqual(report.monthly_csv(orders), "order,date,parcels,total\n3,2026-04-01,2,32.88\nTOTAL,,2,32.88\n")

    def test_cli_includes_the_surcharge(self):
        self.assertEqual(run_cli(["quote", "1500", "4"]), (0, "15.50\n"))
        self.assertEqual(run_cli(["quote", "1500", "4", "--express"]), (0, "17.38\n"))
        self.assertEqual(run_cli(["quote", "1500", "3"]), (0, "9.60\n"))

    def test_label_of_a_zone_4_parcel_says_remote(self):
        self.assertEqual(labels.label_text(P(1500, 4)), "ZONE 4 REMOTE | 1.5 kg | STANDARD | 15.50")
        self.assertEqual(labels.label_text(P(1500, 4, True)), "ZONE 4 REMOTE | 1.5 kg | EXPRESS | 17.38")

    def test_other_labels_keep_their_format(self):
        self.assertEqual(labels.label_text(P(1500, 3)), "ZONE 3 | 1.5 kg | STANDARD | 9.60")


if __name__ == "__main__":
    unittest.main()
