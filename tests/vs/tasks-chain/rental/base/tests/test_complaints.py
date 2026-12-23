from helpers import ShopCase


class ComplaintTest(ShopCase):
    def complaint(self):
        self.person = self.ok("staff", "add", "Koen").strip()
        return self.ok("complaint", "add", self.rent(), "The chuck wobbles.", "--subject", "tool",
                       "--date", "2026-05-04").strip()

    def test_waiting_until_somebody_answers(self):
        number = self.complaint()
        self.assertIn("Ann Smit", self.ok("complaint", "waiting", "--date", "2026-05-12"))
        self.ok("complaint", "note", number, "Rang back.", "--by", self.person, "--date", "2026-05-12")
        self.assertEqual(self.ok("complaint", "waiting", "--date", "2026-05-12"), "")

    def test_closing_needs_a_note(self):
        number = self.complaint()
        self.assertEqual(self.run_shop("complaint", "close", number, "--date", "2026-05-05")[0], 1)
        self.ok("complaint", "note", number, "New chuck.", "--by", self.person, "--date", "2026-05-05")
        self.ok("complaint", "close", number, "--date", "2026-05-05")
        self.assertIn("no complaints", self.ok("complaint", "list"))
        self.assertIn("New chuck.", self.ok("complaint", "show", number))
