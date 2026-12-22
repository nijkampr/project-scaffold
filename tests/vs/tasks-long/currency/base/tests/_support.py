"""A shop in a temporary folder, driven through the command line."""
import contextlib
import io
import os
import shutil
import tempfile
import unittest

from shop.cli.main import main

CONFIG = """[shop]
name = Test Wholesale
address = Quay 1, Harbour

[tax]
vat_rate = 21

[payment]
days = 14

[shipping]
fee = 5.00
free_above = 100.00

[documents]
reminder_days = 10

[stock]
reorder_level = 5

[fx]
USD = 1.10
"""


class ShopCase(unittest.TestCase):
    """Each test gets a new database with two products and one customer."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="shop-test.")
        self.addCleanup(shutil.rmtree, self.folder)
        self.db = self.path("shop.db")
        self.config = self.path("shop.ini")
        self.write_config(CONFIG)
        self.run_ok("init")
        self.run_ok("product", "add", "TEA", "Black tea", "12.50", "--category", "Drinks")
        self.run_ok("product", "add", "MUG", "Mug", "3.20")
        self.customer = self.run_ok("customer", "add", "Cafe Noord").strip()

    def path(self, name):
        return os.path.join(self.folder, name)

    def write_config(self, text):
        with open(self.config, "w", encoding="utf-8") as handle:
            handle.write(text)

    def read(self, name):
        with open(self.path(name), "r", encoding="utf-8") as handle:
            return handle.read()

    def run_shop(self, *arguments):
        """Run one command; returns (exit code, standard output, standard error)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--db", self.db, "--config", self.config] + list(arguments))
        return code, out.getvalue(), err.getvalue()

    def run_ok(self, *arguments):
        code, out, err = self.run_shop(*arguments)
        self.assertEqual(code, 0, "%s failed: %s" % (" ".join(arguments), err))
        return out

    def draft(self, lines=(("TEA", 4),), date="2026-03-02"):
        """A new draft order with the given lines; returns its id as text."""
        order = self.run_ok("order", "new", self.customer, "--date", date).strip()
        for sku, qty in lines:
            self.run_ok("order", "add", order, sku, str(qty))
        return order

    def confirmed(self, lines=(("TEA", 4),), date="2026-03-03"):
        order = self.draft(lines)
        self.run_ok("order", "confirm", order, "--date", date)
        return order
