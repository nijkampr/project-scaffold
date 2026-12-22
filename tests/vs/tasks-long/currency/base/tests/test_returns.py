from _support import ShopCase


class ReturnTests(ShopCase):

    def test_return_makes_a_credit_note(self):
        order = self.confirmed((("TEA", 4),))
        note = self.run_ok("return", order, "1", "1", "--date", "2026-03-06").strip()
        text = self.run_ok("doc", "creditnote", note)
        self.assertIn("Credit note CN-000001", text)
        self.assertIn("EUR 12.50", text)
        self.assertIn("EUR 15.13", text)
        self.assertIn("Open: EUR 51.42", self.run_ok("order", "show", order))
