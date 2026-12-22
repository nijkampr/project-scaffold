"""A shop in a temporary folder, driven through cli.main.main, and the fixtures of the tests.

Rates: 1 EUR is USD 1.10, GBP 0.85 or CHF 1.15. Products: A 4.55, B 0.10, C 20.00 EUR. VAT 21%.
C is picked so that every conversion of it is exact: in USD 22.00 net, 4.62 VAT, 26.62 gross,
which is 20.00, 4.20 and 24.20 EUR; in GBP 17.00, 3.57, 20.57; in CHF 23.00, 4.83, 27.83.
"""
import contextlib
import csv
import io
import json
import os
import shutil
import sqlite3
import tempfile
import unittest

from shop import api
from shop.cli.main import main

REPO = os.environ.get("VS_REPO", "")
BASE = os.environ.get("VS_BASE", "")

# The tables of a database at schema 7, the version the repo was given with.
SCHEMA_7 = """
CREATE TABLE categories (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE products (id INTEGER PRIMARY KEY, sku TEXT NOT NULL UNIQUE, name TEXT NOT NULL,
    price_cents INTEGER NOT NULL, category_id INTEGER REFERENCES categories(id), reorder_level INTEGER,
    retired INTEGER NOT NULL DEFAULT 0, supplier_id INTEGER REFERENCES suppliers(id));
CREATE TABLE price_history (id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
    price_cents INTEGER NOT NULL, date TEXT);
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, limit_cents INTEGER, contact TEXT,
    email TEXT, phone TEXT, blocked_reason TEXT);
CREATE TABLE addresses (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    street TEXT NOT NULL, city TEXT NOT NULL, country TEXT NOT NULL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    address_id INTEGER REFERENCES addresses(id), status TEXT NOT NULL, date TEXT NOT NULL,
    confirm_date TEXT, due_date TEXT, copied_from INTEGER REFERENCES orders(id), reference TEXT);
CREATE TABLE order_lines (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
    line_no INTEGER NOT NULL, product_id INTEGER REFERENCES products(id), description TEXT NOT NULL,
    qty INTEGER NOT NULL, unit_cents INTEGER NOT NULL, discount_bp INTEGER NOT NULL DEFAULT 0,
    vat_bp INTEGER NOT NULL, kind TEXT NOT NULL DEFAULT 'goods', UNIQUE (order_id, line_no));
CREATE TABLE audit (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL, action TEXT NOT NULL,
    fields TEXT NOT NULL);
CREATE TABLE payments (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
    date TEXT NOT NULL, amount_cents INTEGER NOT NULL, reference TEXT);
CREATE TABLE returns (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
    date TEXT NOT NULL, reason TEXT, restock INTEGER NOT NULL DEFAULT 1);
CREATE TABLE return_lines (id INTEGER PRIMARY KEY, return_id INTEGER NOT NULL REFERENCES returns(id),
    line_no INTEGER NOT NULL, qty INTEGER NOT NULL, net_cents INTEGER NOT NULL, vat_cents INTEGER NOT NULL);
CREATE TABLE daily_sales (day TEXT PRIMARY KEY, orders INTEGER NOT NULL, net_cents INTEGER NOT NULL,
    vat_cents INTEGER NOT NULL, gross_cents INTEGER NOT NULL);
CREATE TABLE suppliers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, currency TEXT NOT NULL, email TEXT);
CREATE TABLE purchase_invoices (id INTEGER PRIMARY KEY, supplier_id INTEGER NOT NULL REFERENCES suppliers(id),
    number TEXT NOT NULL, date TEXT NOT NULL, currency TEXT NOT NULL, fx_ppm INTEGER NOT NULL,
    UNIQUE (supplier_id, number));
CREATE TABLE purchase_lines (id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL REFERENCES purchase_invoices(id),
    line_no INTEGER NOT NULL, product_id INTEGER NOT NULL REFERENCES products(id), qty INTEGER NOT NULL,
    unit_cents INTEGER NOT NULL);
CREATE TABLE receipts (id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL UNIQUE REFERENCES purchase_invoices(id),
    date TEXT NOT NULL);
CREATE TABLE stock_movements (id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id),
    qty INTEGER NOT NULL, reason TEXT NOT NULL, ref INTEGER NOT NULL, date TEXT NOT NULL);
CREATE TABLE order_notes (id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id),
    date TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE stock_counts (id INTEGER PRIMARY KEY, date TEXT NOT NULL, closed INTEGER NOT NULL DEFAULT 0);
CREATE TABLE stock_count_lines (id INTEGER PRIMARY KEY, count_id INTEGER NOT NULL REFERENCES stock_counts(id),
    product_id INTEGER NOT NULL REFERENCES products(id), expected INTEGER NOT NULL, counted INTEGER NOT NULL,
    UNIQUE (count_id, product_id));
PRAGMA user_version = 7;
"""

# A confirmed EUR order of one C, as an earlier version left it.
ROWS_7 = """
INSERT INTO products (id, sku, name, price_cents) VALUES (1, 'C', 'Crate', 2000);
INSERT INTO price_history (id, product_id, price_cents) VALUES (1, 1, 2000);
INSERT INTO customers (id, name) VALUES (1, 'Old Customer');
INSERT INTO orders (id, customer_id, status, date, confirm_date, due_date)
    VALUES (1, 1, 'confirmed', '2026-01-05', '2026-01-06', '2026-02-05');
INSERT INTO order_lines (id, order_id, line_no, product_id, description, qty, unit_cents, vat_bp)
    VALUES (1, 1, 1, 1, 'Crate', 1, 2000, 2100);
INSERT INTO audit (id, order_id, action, fields) VALUES (1, 1, 'create', '[]');
INSERT INTO stock_movements (id, product_id, qty, reason, ref, date) VALUES (1, 1, -1, 'sale', 1, '2026-01-06');
INSERT INTO daily_sales VALUES ('2026-01-06', 1, 2000, 420, 2420);
"""


def config_text(currencies="USD, GBP, CHF", usd="1.10", fee=None, free_above=None):
    """The INI file; with currencies None it has no [sales] section, as before the feature."""
    text = "[shop]\nname = Test Wholesale\n[tax]\nvat_rate = 21\n[payment]\ndays = 14\n"
    if fee is not None:
        text += "[shipping]\nfee = %s\n" % fee
        if free_above is not None:
            text += "free_above = %s\n" % free_above
    if currencies is not None:
        text += "[sales]\ncurrencies = %s\n" % currencies
    return text + "[fx]\nUSD = %s\nGBP = 0.85\nCHF = 1.15\n" % usd


class ShopCase(unittest.TestCase):
    """A new database with the products A, B and C and one customer for each test."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="vs-currency.")
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.db = self.path("shop.db")
        self.config = self.path("shop.ini")
        self._ready = False
        self._config = {}

    def path(self, name):
        return os.path.join(self.folder, name)

    # -- the configuration and the command line

    def configure(self, **changes):
        """Change the configuration; the arguments are those of config_text."""
        self._config.update(changes)
        self.write(self.config, config_text(**self._config))

    def write(self, path, text):
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def run_shop(self, *argv, db=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--db", db or self.db, "--config", self.config] + [str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *argv, db=None):
        code, out, err = self.run_shop(*argv, db=db)
        self.assertEqual(code, 0, "%s failed: %s" % (" ".join(str(a) for a in argv), err))
        return out

    # -- fixtures

    def shop(self, **config):
        """Write the configuration and fill the shop: call once before ordering."""
        self.configure(**config)
        self.ok("init")
        for sku, price in (("A", "4.55"), ("B", "0.10"), ("C", "20.00")):
            self.ok("product", "add", sku, "Item " + sku, price)
        self.customer = self.ok("customer", "add", "Cafe Noord").strip()
        self._ready = True

    def new_customer(self, name, *options):
        return self.ok("customer", "add", name, *options).strip()

    def draft(self, currency=None, lines=(("C", 1),), customer=None):
        """A draft of 2026-03-02; returns its id."""
        if not self._ready:
            self.shop()
        argv = ["order", "new", customer or self.customer, "--date", "2026-03-02"]
        if currency is not None:
            argv += ["--currency", currency]
        order = self.ok(*argv).strip()
        for sku, qty in lines:
            self.ok("order", "add", order, sku, qty)
        return order

    def confirm(self, order, date="2026-03-03"):
        return self.ok("order", "confirm", order, "--date", date)

    def sold(self, currency=None, lines=(("C", 1),), customer=None):
        """A confirmed order; returns its id."""
        order = self.draft(currency, lines, customer)
        self.confirm(order)
        return order

    # -- reading what came out

    def show(self, order, db=None):
        return self.ok("order", "show", order, db=db)

    def audit(self, order):
        """(action, whole line) per entry of `audit show`."""
        return [(line.split()[1], line) for line in self.ok("audit", "show", order).splitlines() if line]

    def audit_of(self, order, action):
        lines = [line for name, line in self.audit(order) if name == action]
        self.assertTrue(lines, "no %s entry in the audit trail" % action)
        return "\n".join(lines)

    def assert_in_all(self, text, *parts):
        for part in parts:
            self.assertIn(part, text)

    def assert_in_none(self, text, *parts):
        for part in parts:
            self.assertNotIn(part, text)

    def csv_rows(self, path):
        with open(path, encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def orders_csv(self):
        self.ok("export", "csv", self.path("csv"))
        return {row["id"]: row for row in self.csv_rows(os.path.join(self.path("csv"), "orders.csv"))}

    def ledger(self):
        """(doc, account) -> row of the exported journal."""
        self.ok("export", "ledger", self.path("ledger.csv"))
        return {(row["doc"], row["account"]): row for row in self.csv_rows(self.path("ledger.csv"))}

    def connect(self, path=None):
        conn = api.connect(path or self.db)
        self.addCleanup(conn.close)
        return conn

    def old_database(self):
        """A file of schema 7 with one confirmed EUR order; returns its path."""
        path = self.path("old.db")
        conn = sqlite3.connect(path)
        conn.executescript(SCHEMA_7 + ROWS_7)
        conn.commit()
        conn.close()
        return path

    # -- the files of the repo

    def repo_file(self, name, root=None):
        root = root or REPO
        self.assertTrue(root and os.path.isdir(root), "VS_REPO and VS_BASE are set by check.py")
        with open(os.path.join(root, name), encoding="utf-8") as handle:
            return handle.read()

    def base_file(self, name):
        return self.repo_file(name, BASE)


__all__ = ["ShopCase", "api", "config_text", "json", "os", "sqlite3"]
