from _support import CONFIG, ShopCase

from shop import api


class WarehouseDocumentTests(ShopCase):

    def test_delivery_note_has_quantities_and_room_to_sign(self):
        order = self.confirmed((("TEA", 4), ("MUG", 2)))
        text = self.run_ok("doc", "delivery", order)
        self.assertIn("Delivery note", text)
        self.assertIn("Cafe Noord", text)
        self.assertIn("4  TEA", text)
        self.assertIn("Received by:", text)
        self.assertNotIn("EUR", text)

    def test_delivery_note_needs_a_confirmed_order(self):
        order = self.draft()
        self.assertEqual(self.run_shop("doc", "delivery", order)[0], 2)

    def test_footer_is_printed_when_set(self):
        order = self.confirmed()
        self.write_config(CONFIG.replace("reminder_days = 10",
                                         "reminder_days = 10\nfooter = Check the boxes"))
        self.assertIn("Check the boxes", self.run_ok("doc", "delivery", order))

    def test_labels_count_the_boxes(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        api.add_address(conn, int(self.customer), "Dock 3", "Havenstad")
        order = self.confirmed()
        text = self.run_ok("doc", "labels", order, "--boxes", "2")
        self.assertIn("Dock 3", text)
        self.assertIn("Box 1 of 2", text)
        self.assertIn("Box 2 of 2", text)
        self.assertEqual(self.run_shop("doc", "labels", order, "--boxes", "0")[0], 2)

    def test_pick_list_adds_quantities_of_confirmed_orders(self):
        self.confirmed((("TEA", 4),))
        self.confirmed((("TEA", 3), ("MUG", 1)))
        self.draft((("TEA", 100),))
        text = self.run_ok("doc", "pick-list", "--date", "2026-03-03")
        self.assertIn("TEA     7", text)
        self.assertIn("MUG     1", text)
        self.assertEqual(
            self.run_ok("doc", "pick-list", "--date", "2026-03-09").strip(),
            "Nothing to pick.")
