import os

from helpers import ShopCase


class IntakeTest(ShopCase):
    def file(self, *lines):
        path = os.path.join(self.folder, "tools.csv")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(("code,name,group,day,week,value",) + lines) + "\n")
        return path

    def test_check_then_add(self):
        path = self.file("S1,Sander,drills,9.00,36.00,120.00", "S2,Sander,drills,9.00,36.00,120.00")
        self.assertIn("2 tools ready", self.ok("intake", path, "--check"))
        self.assertNotIn("S1", self.ok("tool", "list"))
        self.assertIn("2 tools added", self.ok("intake", path))

    def test_a_bad_line_adds_nothing(self):
        path = self.file("S1,Sander,drills,9.00,36.00,120.00", "S2,Sander,saws,9.00,36.00,120.00")
        code, _, err = self.run_shop("intake", path)
        self.assertEqual(code, 1)
        self.assertIn("line 3", err)
        self.assertNotIn("S1", self.ok("tool", "list"))
