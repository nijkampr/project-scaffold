import csv
import json

from _support import ShopCase

from shop import api


class OrderEditingTests(ShopCase):

    def test_set_qty_changes_one_line(self):
        order = self.draft((("TEA", 4), ("MUG", 2)))
        self.run_ok("order", "set-qty", order, "2", "5")
        text = self.run_ok("order", "show", order)
        self.assertIn("5 x EUR 3.20  net EUR 16.00", text)
        self.assertIn("4 x EUR 12.50", text)

    def test_set_qty_refuses_zero_and_an_unknown_line(self):
        order = self.draft()
        self.assertEqual(self.run_shop("order", "set-qty", order, "1", "0")[0], 2)
        self.assertEqual(self.run_shop("order", "set-qty", order, "9", "1")[0], 2)

    def test_remove_line_closes_the_gap(self):
        order = self.draft((("TEA", 4), ("MUG", 2)))
        self.run_ok("order", "remove-line", order, "1")
        lines = self.run_ok("order", "show", order)
        self.assertIn("1  MUG", lines)
        self.assertNotIn("Black tea", lines)
        audit = self.run_ok("audit", "show", order)
        self.assertIn("remove-line line=1", audit)
        self.assertIn("renumbered=1", audit)

    def test_confirmed_order_cannot_be_edited(self):
        order = self.confirmed()
        for command in (("set-qty", order, "1", "2"), ("remove-line", order, "1")):
            code, _, err = self.run_shop("order", *command)
            self.assertEqual(code, 2)
            self.assertIn("draft", err)

    def test_reference_is_shown_audited_and_copied(self):
        order = self.draft()
        self.run_ok("order", "reference", order, "PO 7781")
        self.assertIn("Reference: PO 7781", self.run_ok("order", "show", order))
        self.assertIn('set-reference reference="PO 7781"', self.run_ok("audit", "show", order))
        copy = self.run_ok("order", "copy", order, "--date", "2026-03-09").strip()
        self.assertIn("Reference: PO 7781", self.run_ok("order", "show", copy))

    def test_reference_reaches_invoice_and_csv(self):
        order = self.draft()
        self.run_ok("order", "reference", order, "PO-1")
        self.run_ok("order", "confirm", order, "--date", "2026-03-03")
        self.assertIn("Reference: PO-1", self.run_ok("doc", "invoice", order))
        self.run_ok("export", "csv", self.path("out"))
        with open(self.path("out/orders.csv"), newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(rows[0]["reference"], "PO-1")

    def test_notes_are_listed_in_order_of_entry(self):
        order = self.draft()
        self.run_ok("order", "note", order, "Ring the bell", "--date", "2026-03-02")
        self.run_ok("order", "note", order, "Back door", "--date", "2026-03-01")
        lines = self.run_ok("order", "notes", order).splitlines()
        self.assertEqual(lines, ["2026-03-02  Ring the bell", "2026-03-01  Back door"])
        self.assertIn(" note ", self.run_ok("audit", "show", order))

    def test_an_empty_note_is_refused(self):
        order = self.draft()
        self.assertEqual(
            self.run_shop("order", "note", order, "  ", "--date", "2026-03-02")[0], 2)
        self.assertEqual(self.run_ok("order", "notes", order).strip(), "No notes.")

    def test_history_lists_the_status_changes(self):
        order = self.confirmed()
        self.run_ok("order", "cancel", order)
        lines = self.run_ok("order", "history", order).splitlines()
        self.assertEqual([line.split()[0] for line in lines], ["draft", "confirmed", "cancelled"])

    def test_list_filters_by_status_and_customer(self):
        first = self.confirmed()
        second = self.draft()
        drafts = self.run_ok("order", "list", "--status", "draft")
        self.assertIn("order %s  draft" % second, drafts)
        self.assertNotIn("order %s " % first, drafts)
        self.assertEqual(self.run_ok("order", "list", "--customer", "99").strip(), "No orders.")

    def test_set_address(self):
        self.run_ok("address", "add", self.customer, "Dock 3", "Havenstad")
        self.run_ok("address", "add", self.customer, "Quay 9", "Zeedorp", "--country", "BE")
        order = self.draft()
        self.run_ok("order", "set-address", order, "2")
        self.assertIn("Quay 9; Zeedorp, BE", self.run_ok("order", "show", order))

    def test_notes_and_reference_survive_the_export(self):
        order = self.draft()
        self.run_ok("order", "reference", order, "PO-1")
        self.run_ok("order", "note", order, "Ring", "--date", "2026-03-02")
        self.run_ok("export", "json", self.path("all.json"))
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("all.json"))
        self.assertIn("Ring", self.run_ok("order", "notes", order))
        self.assertIn("Reference: PO-1", self.run_ok("order", "show", order))

    def test_an_export_without_the_new_fields_imports(self):
        self.draft()
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        api.export_json(conn, self.path("all.json"))
        content = json.loads(self.read("all.json"))
        content.pop("order_notes")
        for order in content["orders"]:
            order.pop("reference")
        for customer in content["customers"]:
            for name in ("contact", "email", "phone", "blocked_reason"):
                customer.pop(name)
        with open(self.path("old.json"), "w", encoding="utf-8") as handle:
            json.dump(content, handle)
        self.db = self.path("copy.db")
        self.run_ok("init")
        self.run_ok("import", "json", self.path("old.json"))
        self.assertIn("(draft)", self.run_ok("order", "show", "1"))
