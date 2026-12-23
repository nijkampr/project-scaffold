import os

from helpers import ShopCase


class DeliveryTest(ShopCase):
    def run_of(self):
        self.driver = self.ok("staff", "add", "Sam", "--role", "driver").strip()
        return self.ok("run", "plan", self.driver, "--date", "2026-05-04").strip()

    def test_only_a_driver_and_one_run_a_day(self):
        clerk = self.ok("staff", "add", "Koen").strip()
        self.assertEqual(self.run_shop("run", "plan", clerk, "--date", "2026-05-04")[0], 1)
        self.run_of()
        self.assertEqual(self.run_shop("run", "plan", self.driver, "--date", "2026-05-04")[0], 1)

    def test_stops_order_and_sheet(self):
        run = self.run_of()
        first = self.rent()
        self.ok("tool", "add", "D2", "Small drill", "--group", "drills", "--day", "8.00", "--week", "32.00",
                "--value", "90.00")
        second = self.ok("rental", "out", self.customer, "D2", "--date", "2026-05-04", "--days", "1").strip()
        self.ok("run", "stop", run, first)
        self.ok("run", "stop", run, second, "--note", "ring at the side door")
        self.ok("run", "first", run, second)
        path = os.path.join(self.folder, "run.txt")
        self.ok("run", "sheet", run, "--file", path)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        self.assertLess(text.index("D2"), text.index("D1"))
        self.ok("run", "done", run, second)
        self.assertIn("1 done", self.ok("run", "list", "--date", "2026-05-04"))
