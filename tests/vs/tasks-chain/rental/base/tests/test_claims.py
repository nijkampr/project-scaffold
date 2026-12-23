from helpers import ShopCase


class ClaimTest(ShopCase):
    def claim(self):
        self.asker = self.ok("staff", "add", "Koen").strip()
        self.other = self.ok("staff", "add", "An").strip()
        return self.ok("claim", "ask", self.asker, "6.20", "screws", "--date", "2026-05-04").strip()

    def test_somebody_else_approves(self):
        number = self.claim()
        self.assertEqual(self.run_shop("claim", "approve", number, "--by", self.asker)[0], 1)
        self.ok("claim", "approve", number, "--by", self.other)

    def test_paying_takes_it_from_the_till(self):
        number = self.claim()
        self.assertEqual(self.run_shop("claim", "pay", number, "--date", "2026-05-05")[0], 1)
        self.ok("claim", "approve", number, "--by", self.other)
        self.ok("claim", "pay", number, "--date", "2026-05-05")
        self.assertIn("EUR -6.20", self.ok("till", "show", "--date", "2026-05-05"))
        self.assertIn("EUR 6.20", self.ok("figures", "2026-05"))

    def test_a_refused_one_is_not_paid(self):
        number = self.claim()
        self.ok("claim", "refuse", number)
        self.assertEqual(self.run_shop("claim", "pay", number, "--date", "2026-05-05")[0], 1)
        self.assertIn("refused", self.ok("claim", "list", "--state", "refused"))
