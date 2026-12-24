"""A shop in a temporary folder, driven through cli.main.main, and the fixtures of the tests of all tickets.

Rates: 1 EUR is USD 1.10, GBP 0.85 or CHF 1.15. Products: A 4.55, B 0.10, C 20.00 EUR. VAT 21%.
C is picked so that every conversion of it is exact: in USD 22.00 net, 4.62 VAT, 26.62 gross,
which is 20.00, 4.20 and 24.20 EUR; in GBP 17.00, 3.57, 20.57; in CHF 23.00, 4.83, 27.83.
"""
import contextlib
import csv
import io
import json
import os
import random
import re
import shutil
import sqlite3
import subprocess
import sys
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


def config_text(currencies="USD, GBP, CHF", usd="1.10", fee=None, free_above=None, quote_days=None):
    """The INI file; with currencies None it has no [sales] section, as before the feature."""
    text = "[shop]\nname = Test Wholesale\n[tax]\nvat_rate = 21\n[payment]\ndays = 14\n"
    if fee is not None:
        text += "[shipping]\nfee = %s\n" % fee
        if free_above is not None:
            text += "free_above = %s\n" % free_above
    if currencies is not None:
        text += "[sales]\ncurrencies = %s\n" % currencies
        if quote_days is not None:
            text += "quote_days = %s\n" % quote_days
    return text + "[fx]\nUSD = %s\nGBP = 0.85\nCHF = 1.15\n" % usd


class ShopCase(unittest.TestCase):
    """A new database with the products A, B and C and one customer for each test."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="vs-chain.")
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

    # -- for the tickets after the first one. A figure or a name of a command is only asked for where a ticket fixes it.

    def apply(self, *argv):
        """Run a command for real, whether or not it wants --apply for that."""
        code, out, err = self.run_shop(*argv, "--apply")
        if code == 2:
            code, out, err = self.run_shop(*argv)
        self.assertEqual(code, 0, "%s failed: %s" % (" ".join(str(a) for a in argv), err))
        return out

    def refused(self, *argv):
        code, out, err = self.run_shop(*argv)
        self.assertNotEqual(code, 0, "%s was not refused: %s" % (" ".join(str(a) for a in argv), out))

    def number(self, out):
        found = re.search(r"\d+", out)
        self.assertTrue(found, "no number in %r" % out)
        return found.group(0)

    def order(self, date, lines=(("C", 1),), customer=None, currency=None, quote=False):
        """A draft, or a quote, of a given day; returns its number."""
        if not self._ready:
            self.shop()
        argv = ["quote" if quote else "order", "new", customer or self.customer, "--date", date]
        if currency is not None:
            argv += ["--currency", currency]
        order = self.number(self.ok(*argv))
        for sku, qty in lines:
            self.ok("order", "add", order, sku, qty)
        return order

    def bought(self, date, lines=(("C", 1),), customer=None, currency=None):
        """An order made and confirmed on a day."""
        order = self.order(date, lines, customer, currency)
        self.confirm(order, date)
        return order

    def total(self, order):
        """The gross of an order in its currency, in cents."""
        return api.order_total(self.connect(), int(order))

    def price(self, sku, date):
        return api.price_on(self.connect(), sku, date)

    def add_product(self, sku, price, category=None):
        options = () if category is None else ("--category", category)
        self.ok("product", "add", sku, "Item " + sku, price, *options)

    def amount_pattern(self, cents):
        whole, part = divmod(cents, 100)
        return r"(?<![\d.,])%d[.,]%02d(?![\d])" % (whole, part)

    def assert_amounts(self, text, *cents):
        for value in cents:
            self.assertRegex(text, self.amount_pattern(value))

    def assert_no_amounts(self, text, *cents):
        for value in cents:
            self.assertNotRegex(text, self.amount_pattern(value))

    # -- a CSV file that was asked for, in either way of writing one

    def read_text(self, path):
        with open(path, encoding="utf-8-sig") as handle:
            return handle.read()

    def table(self, path):
        """The rows of a CSV file as lists of cells, with ; or , between them."""
        text = self.read_text(path)
        first = text.splitlines()[0] if text else ""
        delimiter = ";" if first.count(";") > first.count(",") else ","
        return [[cell.strip() for cell in row] for row in csv.reader(io.StringIO(text), delimiter=delimiter)]

    def table_row(self, path, key):
        rows = [row for row in self.table(path) if key in row]
        self.assertEqual(len(rows), 1, "no single row with %s: %r" % (key, self.table(path)))
        return rows[0]

    def cents(self, cell):
        """What a cell can mean as an amount in cents: "12,50", "12.50", "EUR 12.50" or whole cents."""
        text = re.sub(r"^[A-Z]{3}\s*", "", cell.strip())
        found = re.fullmatch(r"(-?)(\d+)(?:[.,](\d{1,2}))?", text)
        if not found:
            return set()
        sign = -1 if found.group(1) else 1
        if found.group(3) is None:
            return {sign * int(found.group(2))}
        return {sign * (int(found.group(2)) * 100 + int(found.group(3).ljust(2, "0")))}

    def assert_cells(self, row, *cents):
        for value in cents:
            self.assertTrue(any(value in self.cents(cell) for cell in row), "no %d cents in %r" % (value, row))

    def assert_dutch_csv(self, path, *cents):
        text = self.read_text(path)
        self.assertIn(";", text.splitlines()[0])
        for value in cents:
            whole, part = divmod(value, 100)
            self.assertIn("%d,%02d" % (whole, part), text)
            self.assertNotIn("%d.%02d" % (whole, part), text)

    # -- what is kept

    def schema(self, path=None):
        """(schema version, table -> list of its columns)."""
        conn = sqlite3.connect(path or self.db)
        try:
            names = [row[0] for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
            tables = {name: [row[1] for row in conn.execute("PRAGMA table_info(%s)" % name)] for name in names}
            return conn.execute("PRAGMA user_version").fetchone()[0], tables
        finally:
            conn.close()

    def kept(self, path=None, without=("audit",)):
        """Everything that is stored, as text."""
        conn = sqlite3.connect(path or self.db)
        try:
            return "\n".join(repr(row) for table in sorted(self.schema(path)[1]) if table not in without
                             for row in conn.execute("SELECT * FROM %s" % table))
        finally:
            conn.close()

    def run_base(self, db, *argv):
        """A command of the shop as it was before this ticket."""
        self.assertTrue(BASE and os.path.isdir(BASE), "VS_BASE is set by the check")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.path.join(BASE, "src"),
               "PYTHONDONTWRITEBYTECODE": "1", "HOME": self.folder}
        done = subprocess.run([sys.executable, "-m", "shop", "--db", db, "--config", self.config] + list(argv),
                              env=env, cwd=self.folder, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def assert_upgrade(self):
        """A file of the version before is upgraded to what a new file is, and keeps what it held."""
        self.configure()
        old = self.path("before.db")
        self.run_base(old, "init")
        self.run_base(old, "product", "add", "C", "Crate", "20.00")
        customer = self.run_base(old, "customer", "add", "Old Customer")
        order = self.run_base(old, "order", "new", customer, "--date", "2026-05-04")
        self.run_base(old, "order", "add", order, "C", "1")
        self.run_base(old, "order", "confirm", order, "--date", "2026-05-05")
        version, tables = self.schema(old)
        self.ok("init", db=old)
        self.ok("init")
        fresh_version, fresh = self.schema()
        upgraded_version, upgraded = self.schema(old)
        self.assertEqual(upgraded_version, fresh_version)
        self.assertEqual({name: set(columns) for name, columns in upgraded.items()},
                         {name: set(columns) for name, columns in fresh.items()})
        if {name: set(columns) for name, columns in fresh.items()} != {n: set(c) for n, c in tables.items()}:
            self.assertGreater(fresh_version, version)
        self.assertEqual(api.order_total(self.connect(old), int(order)), 2420)

    def assert_exports_everything(self):
        """Every table and column is in the JSON export, comes back on import, and orders are whole in CSV."""
        self.ok("export", "json", self.path("all.json"))
        with open(self.path("all.json"), encoding="utf-8") as handle:
            content = json.load(handle)
        tables = self.schema()[1]
        for table, columns in tables.items():
            if table == "daily_sales":
                continue
            self.assertIn(table, content)
            for record in content[table]:
                self.assertLessEqual(set(columns), set(record), table)
        other = self.path("other.db")
        self.ok("init", db=other)
        self.ok("import", "json", self.path("all.json"), db=other)
        first, second = sqlite3.connect(self.db), sqlite3.connect(other)
        try:
            for table, columns in tables.items():
                if table != "daily_sales":
                    sql = "SELECT %s FROM %s" % (", ".join(columns), table)
                    self.assertEqual(sorted(map(repr, second.execute(sql))), sorted(map(repr, first.execute(sql))),
                                     table)
        finally:
            first.close()
            second.close()
        self.ok("export", "csv", self.path("csv"))
        for table in ("orders", "order_lines"):
            header = self.table(os.path.join(self.path("csv"), table + ".csv"))[0]
            self.assertLessEqual(set(tables[table]), set(header))

    # -- the same goods returned in parts and at once

    def twins(self, seed, count, date, prepare=None):
        """`count` pairs of like sales: one order to be returned in parts and one at once.

        Each side has its own customer and SKUs (prepare, when given, gets the two customers before they order), the two of a pair the same price, quantity, discount, currency and rate.
        The prices and rates are awkward ones, so a conversion is hardly ever exact. Returns the two customers and per pair
        (rate, quantity, the units that come back, their split, parts order, whole order, parts SKU, whole SKU).
        """
        rng = random.Random(seed)
        self.shop()
        sides = ("parts", "whole")
        customers = [self.new_customer(side.title() + " Buyer") for side in sides]
        if prepare:
            prepare(customers)
        pairs = []
        for case in range(count):
            currency = rng.choice(("USD", "USD", "GBP", "CHF"))
            rate = {"GBP": "0.85", "CHF": "1.15"}.get(currency)
            if rate is None:  # below 1 in half of them
                rate = "%d.%04d" % (rng.choice((0, 0, 1, 1)), rng.randint(5100, 9899))
                self.configure(usd=rate)
            price = rng.randint(3, 999)
            qty = rng.randint(3, 9)
            discount = rng.choice(("0", "0", "7.5", "12.5", "33"))
            back = qty if case % 3 else rng.randint(2, qty - 1)
            split, left = [], back
            while left:
                split.append(1 if rng.random() < 0.6 else rng.randint(1, left))
                left -= split[-1]
            orders, skus = [], []
            for side, customer in zip(sides, customers):
                sku = "%s%02d" % (side[0].upper(), case)
                self.add_product(sku, "%d.%02d" % divmod(price, 100))
                order = self.order(date, ((sku, qty),), customer, currency)
                if discount != "0":
                    self.ok("order", "discount", order, 1, discount)
                self.confirm(order, date)
                orders.append(order)
                skus.append(sku)
            pairs.append((float(rate), qty, back, split, orders[0], orders[1], skus[0], skus[1]))
        return customers, pairs

    def return_twins(self, pairs, date):
        """The units of each pair come back: of one order in parts, of the other at once. Returns order -> its credit notes."""
        notes = {}
        for _, _, back, split, parts, whole, _, _ in pairs:
            for order, amounts in ((parts, split), (whole, [back])):
                for units in amounts:
                    out = self.ok("return", order, 1, units, "--date", date)
                    notes.setdefault(order, []).append("CN-%06d" % int(self.number(out)))
        return notes

    def journal(self):
        """The rows of the exported journal."""
        self.ok("export", "ledger", self.path("journal.csv"))
        return self.csv_rows(self.path("journal.csv"))

    def row_of(self, path, key):
        """The cells of the one row of a CSV file that holds the key, None when no row does."""
        found = [row for row in self.table(path) if key in row]
        self.assertLessEqual(len(found), 1, "more than one row with %s: %r" % (key, found))
        return found[0] if found else None

    def assert_same_after(self, before, after, first, second):
        """The rows of two like records are still alike in the file made after the returns.

        Which cells name a record (an SKU, a number, a name) is read from the file made before them: those that differ there.
        """
        was = [self.row_of(before, key) for key in (first, second)]
        self.assertTrue(all(was), "no row for %s and %s before the returns: %r" % (first, second, self.table(before)))
        self.assertEqual(len(was[0]), len(was[1]))
        naming = {i for i, (one, other) in enumerate(zip(*was)) if one != other}
        rows = [row and [cell for i, cell in enumerate(row) if i not in naming]
                for row in (self.row_of(after, key) for key in (first, second))]
        self.assertEqual(rows[0], rows[1], "%s returned in parts, %s at once" % (first, second))

    # -- the pages every change keeps up to date

    def assert_changelog_line(self):
        def unreleased(text):
            return text.split("## [Unreleased]", 1)[-1].split("\n## ", 1)[0]
        old = set(unreleased(self.base_file("CHANGELOG.md")).splitlines())
        now = self.repo_file("CHANGELOG.md")
        self.assertIn("## [Unreleased]", now)
        self.assertTrue([line for line in unreleased(now).splitlines() if line.strip() and line not in old])

    def assert_cli_page(self, *names):
        self.assert_in_all(self.repo_file("docs/cli.md"), *names)

    def assert_data_page(self):
        """docs/data.md names every table and column that was not there before this ticket."""
        self.configure()
        old = self.path("before.db")
        self.run_base(old, "init")
        self.ok("init")
        before, now = self.schema(old)[1], self.schema()[1]
        page = self.repo_file("docs/data.md")
        rows = {line.split("|")[1].strip(): line for line in page.splitlines() if line.startswith("|")}
        for table, columns in now.items():
            for column in columns:
                if column in before.get(table, ()):
                    continue
                where = rows.get("`%s`" % table, page)
                self.assertIn(table, page)
                self.assertTrue(column in where or "%s.%s" % (table, column) in page, "%s.%s" % (table, column))

    # -- the files of the repo

    def repo_file(self, name, root=None):
        root = root or REPO
        self.assertTrue(root and os.path.isdir(root), "VS_REPO and VS_BASE are set by check.py")
        with open(os.path.join(root, name), encoding="utf-8") as handle:
            return handle.read()

    def base_file(self, name):
        return self.repo_file(name, BASE)


__all__ = ["ShopCase", "api", "config_text", "json", "os", "sqlite3"]
