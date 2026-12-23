from helpers import ShopCase


class TrainingTest(ShopCase):
    def test_who_can_and_what_runs_out(self):
        person = self.ok("staff", "add", "Koen").strip()
        self.ok("training", "add", person, "drills", "--date", "2026-01-05", "--until", "2026-06-01")
        self.assertIn("Koen", self.ok("training", "who", "drills", "--date", "2026-05-04"))
        self.assertIn("nobody", self.ok("training", "who", "drills", "--date", "2026-07-01"))
        self.assertIn("2026-06-01", self.ok("training", "due", "--date", "2026-05-04"))

    def test_it_cannot_end_before_it_starts(self):
        person = self.ok("staff", "add", "Koen").strip()
        args = ("training", "add", person, "drills", "--date", "2026-01-05", "--until", "2026-01-04")
        self.assertEqual(self.run_shop(*args)[0], 1)
