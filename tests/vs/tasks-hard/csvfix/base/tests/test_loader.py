import os
import tempfile
import unittest

from tally import loader


class LoaderTest(unittest.TestCase):
    def write(self, text):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = os.path.join(d.name, "e.csv")
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return p

    def test_load(self):
        p = self.write("date,category,amount\n2026-03-01,food,12.50\n2026-03-02,fuel,40\n")
        self.assertEqual(loader.load(p), [("2026-03-01", "food", 1250), ("2026-03-02", "fuel", 4000)])

    def test_total(self):
        p = self.write("date,category,amount\n2026-03-01,food,12.50\n2026-03-02,fuel,40\n")
        self.assertEqual(loader.total_cents(p), 5250)

    def test_wrong_header(self):
        p = self.write("day,category,amount\n")
        with self.assertRaises(loader.ImportFailed):
            loader.load(p)


if __name__ == "__main__":
    unittest.main()
