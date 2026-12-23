from helpers import ShopCase


class AgendaTest(ShopCase):
    def test_the_morning_page(self):
        self.rent()
        text = self.ok("agenda", "--date", "2026-05-08")
        self.assertIn("was due 2026-05-06", text)
        self.assertIn("Delivery runs\n  nothing", text)

    def test_a_closed_day_is_said(self):
        self.ok("closed", "add", "2026-05-05", "holiday")
        self.assertIn("closed: holiday", self.ok("agenda", "--date", "2026-05-05"))
