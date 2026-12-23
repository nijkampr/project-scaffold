import os

from helpers import ShopCase


class QuoteTest(ShopCase):
    def quote(self):
        return self.ok("quote", "make", self.customer, "D1", "--date", "2026-05-04", "--days", "3")

    def test_a_quote_names_its_price_and_end(self):
        text = self.quote()
        self.assertIn("EUR 36.00", text)
        self.assertIn("2026-05-18", text)
        self.assertIn("EUR 36.00", self.ok("quote", "show", "1"))

    def test_a_quote_books_nothing(self):
        self.quote()
        self.rent()

    def test_a_withdrawn_quote_is_not_listed(self):
        self.quote()
        self.ok("quote", "withdraw", "1", "--why", "asked twice")
        self.assertNotIn("Ann Smit", self.ok("quote", "list", "--date", "2026-05-05"))


class FindTest(ShopCase):
    def test_find_by_part_of_a_name(self):
        self.assertIn("Ann Smit", self.ok("find", "customer", "smi"))
        self.assertIn("D1", self.ok("find", "tool", "hammer"))
        self.assertIn("no tool", self.ok("find", "tool", "%%"))
        self.assertEqual(self.run_shop("find", "tool", "a")[0], 1)

    def test_history_of_a_tool(self):
        self.assertIn("never rented", self.ok("find", "history", "D1"))
        self.rent()
        self.assertIn("still out", self.ok("find", "history", "D1"))


class DatabaseTest(ShopCase):
    def test_check_and_backup(self):
        self.rent()
        self.assertIn("nothing wrong", self.ok("data", "check"))
        path = os.path.join(self.folder, "copy.db")
        self.ok("data", "backup", path)
        self.assertIn("1 rentals", self.ok("data", "verify", path))
        self.assertEqual(self.run_shop("data", "backup", path)[0], 1)


class PaperTest(ShopCase):
    def test_price_list_and_labels(self):
        self.assertIn("EUR 48.00", self.ok("print", "prices", "--date", "2026-05-04"))
        path = os.path.join(self.folder, "labels.txt")
        self.ok("print", "labels", path, "D1")
        with open(path, encoding="utf-8") as handle:
            self.assertIn("Hammer drill", handle.read())
