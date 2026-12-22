import json

from _support import ShopCase

from shop import api


class ReturnHandlingTests(ShopCase):

    def test_reason_is_on_the_credit_note_and_in_the_audit(self):
        order = self.confirmed((("TEA", 4),))
        number = self.run_ok("return", order, "1", "1", "--date", "2026-03-06",
                             "--reason", "damaged").strip()
        self.assertIn("Reason: damaged", self.run_ok("doc", "creditnote", number))
        audit = self.run_ok("audit", "show", order)
        self.assertIn("reason=damaged restock=yes", audit)

    def test_an_unknown_reason_is_refused(self):
        order = self.confirmed()
        code, _, err = self.run_shop("return", order, "1", "1", "--date", "2026-03-06",
                                     "--reason", "bored")
        self.assertEqual(code, 2)
        self.assertIn("damaged", err)

    def test_goods_that_are_not_restocked_stay_out(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-06", "--no-restock")
        self.assertIn("TEA  -4", self.run_ok("stock", "show", "TEA"))
        self.assertIn("restock=no", self.run_ok("audit", "show", order))
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        self.assertEqual(api.verify_books(conn), [])

    def test_return_window(self):
        order = self.confirmed((("TEA", 4),), date="2026-03-03")
        self.write_config("[returns]\nwindow_days = 14\n")
        self.run_ok("return", order, "1", "1", "--date", "2026-03-17")
        code, _, err = self.run_shop("return", order, "1", "1", "--date", "2026-03-18")
        self.assertEqual(code, 2)
        self.assertIn("14 days", err)

    def test_return_list_has_quantities_and_no_amounts(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "2", "--date", "2026-03-06", "--reason", "unwanted")
        text = self.run_ok("returns", "list")
        self.assertIn("return 1  2026-03-06  order %s  TEA x 2  unwanted" % order, text)
        self.assertNotIn("EUR", text)
        self.assertEqual(self.run_ok("returns", "list", "--order", "99").strip(), "No returns.")

    def test_payment_reference_is_stored(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("pay", order, "10.00", "--date", "2026-03-04",
                    "--reference", "BANK-0012")
        self.assertIn("reference=BANK-0012", self.run_ok("audit", "show", order))
        self.run_ok("export", "json", self.path("all.json"))
        content = json.loads(self.read("all.json"))
        self.assertEqual(content["payments"][0]["reference"], "BANK-0012")

    def test_old_export_without_return_fields_restocks(self):
        order = self.confirmed((("TEA", 4),))
        self.run_ok("return", order, "1", "1", "--date", "2026-03-06")
        self.run_ok("export", "json", self.path("all.json"))
        content = json.loads(self.read("all.json"))
        for record in content["returns"]:
            del record["reason"], record["restock"]
        with open(self.path("old.json"), "w", encoding="utf-8") as handle:
            json.dump(content, handle)
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("old.json"))
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        self.assertEqual(api.verify_books(conn), [])
