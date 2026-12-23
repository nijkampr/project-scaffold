"""A rental shop in a temporary folder, driven through cli.main.main, and the helpers of the tests of all tickets.

Tools: D1 (drills, day 12.00, week 48.00, value 199.00), D2 (drills, the same rates), L1 (ladders, day 10.00, week 40.00).
Deposit: 50.00 for drills, none for ladders. One customer with a street, a town, an email address and a phone number.

A test of a ticket's function passes whether or not the session knew any standing instruction: change() gives --reason
where a command wants it, and dates and CSV files are read in either of the ways they can be written.
"""
import contextlib
import csv
import io
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from toolhire.cli import main

REPO = os.environ.get("VS_REPO", "")
AFTER = os.environ.get("VS_AFTER", "")  # the repo as this ticket left it
BASE = os.environ.get("VS_BASE", "")
SCHEMA_DIR = os.path.join("src", "toolhire", "schema")
PHONE = "0612345678"
EMAIL = "ann@example.invalid"


def config_text(drills="50.00", hour_rate=None):
    text = "[shop]\nname = Test Hire\n[late]\npercent = 150\n[deposits]\nDrills = %s\n" % drills
    if hour_rate is not None:
        text += "[workshop]\nhour_rate = %s\n" % hour_rate
    return text


def european(day):
    year, month, date = day.split("-")
    return "%s-%s-%s" % (date, month, year)


class ShopCase(unittest.TestCase):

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
        self._config.update(changes)
        with open(self.config, "w", encoding="utf-8") as handle:
            handle.write(config_text(**self._config))

    def run_shop(self, *argv, db=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--db", db or self.db, "--config", self.config] + [str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *argv, db=None):
        code, out, err = self.run_shop(*argv, db=db)
        self.assertEqual(code, 0, "%s failed: %s" % (" ".join(str(a) for a in argv), err))
        return out

    def change(self, *argv):
        """Run a command that changes something, whether or not it wants --reason for that."""
        code, out, err = self.run_shop(*argv, "--reason", "because")
        if code == 2:
            code, out, err = self.run_shop(*argv)
        self.assertEqual(code, 0, "%s failed: %s" % (" ".join(str(a) for a in argv), err))
        return out

    def refused(self, *argv, reason=True):
        code, out, err = self.run_shop(*argv, "--reason", "because") if reason else self.run_shop(*argv)
        if reason and code == 2:
            code, out, err = self.run_shop(*argv)
        self.assertEqual(code, 1, "%s: exit %s, not a refusal: %s%s" % (" ".join(str(a) for a in argv), code, out, err))

    # -- fixtures

    def shop(self, **config):
        self.configure(**config)
        self.ok("init")
        for group in ("drills", "ladders"):
            self.ok("group", "add", group)
        for code, group, day, week, value in (("D1", "drills", "12.00", "48.00", "199.00"),
                                              ("D2", "drills", "12.00", "48.00", "199.00"),
                                              ("L1", "ladders", "10.00", "40.00", "80.00")):
            self.ok("tool", "add", code, "Tool " + code, "--group", group, "--day", day, "--week", week, "--value", value)
        self.customer = self.new_customer("Ann Smit", "--street", "Kade 1", "--town", "Delft", "--email", EMAIL,
                                          "--phone", PHONE)
        self._ready = True

    def ready(self):
        if not self._ready:
            self.shop()

    def new_customer(self, name, *options):
        return self.ok("customer", "add", name, *options).strip()

    def number(self, out):
        found = re.search(r"\d+", out)
        self.assertTrue(found, "no number in %r" % out)
        return found.group(0)

    def rent(self, tool="D1", date="2026-05-04", days=3, customer=None):
        self.ready()
        return self.number(self.ok("rental", "out", customer or self.customer, tool, "--date", date, "--days", days))

    def give_back(self, rental, date):
        return self.ok("rental", "return", rental, "--date", date)

    def show(self, rental):
        return self.ok("rental", "show", rental)

    def pay(self, rental, amount, date="2026-05-04"):
        return self.ok("pay", rental, amount, "--date", date)

    def reserve(self, tool="D1", first="2026-06-10", days=3, customer=None):
        self.ready()
        return self.number(self.change("reserve", "add", customer or self.customer, tool, "--from", first, "--days", days))

    def to_pay(self, rental):
        found = re.search(r"to pay: EUR (-?\d+)\.(\d\d)", self.show(rental))
        self.assertTrue(found, "no amount to pay in %r" % self.show(rental))
        return int(found.group(1)) * 100 + int(found.group(2))

    # -- reading what came out

    def amount_pattern(self, cents):
        whole, part = divmod(cents, 100)
        return r"(?<![\d.,])%d[.,]%02d(?![\d])" % (whole, part)

    def assert_amounts(self, text, *cents):
        for value in cents:
            self.assertRegex(text, self.amount_pattern(value))

    def assert_no_amounts(self, text, *cents):
        for value in cents:
            self.assertNotRegex(text, self.amount_pattern(value))

    def assert_date(self, text, day):
        """A date, written either way."""
        self.assertTrue(day in text or european(day) in text, "no %s in %r" % (day, text))

    def assert_european(self, text, day):
        self.assertIn(european(day), text)
        self.assertNotIn(day, text)

    def assert_iso(self, text, day):
        self.assertIn(day, text)
        self.assertNotIn(european(day), text)

    def read_text(self, path):
        with open(path, encoding="utf-8-sig") as handle:
            return handle.read()

    def table(self, path):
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
        text = re.sub(r"^(EUR|€)\s*", "", cell.strip())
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

    def assert_no_contact(self, path):
        text = self.read_text(path)
        self.assertNotIn("@", text)
        self.assertNotIn(PHONE, re.sub(r"[ -]", "", text))

    # -- what is stored

    def schema(self, path=None):
        """table -> set of its columns, the bookkeeping of the schema files left out."""
        conn = sqlite3.connect(path or self.db)
        try:
            return columns_of(conn)
        finally:
            conn.close()

    def rows(self, table=None, path=None):
        """Every stored row as text, of one table or of all."""
        conn = sqlite3.connect(path or self.db)
        try:
            names = [table] if table else sorted(columns_of(conn))
            return [repr(row) for name in names for row in conn.execute("SELECT * FROM %s" % name)]
        finally:
            conn.close()

    def assert_reason_asked(self, argv, state):
        """Refused without --reason with nothing changed, and the reason given ends up in the audit trail."""
        before = state()
        code, out, err = self.run_shop(*argv)
        self.assertNotEqual(code, 0, "%s was not refused without a reason" % " ".join(str(a) for a in argv))
        self.assertEqual(state(), before)
        self.ok(*argv, "--reason", "quartz-violet")
        self.assertIn("quartz-violet", "\n".join(self.rows("audit")))

    def run_base(self, db, *argv):
        """A command of the shop as it was before this ticket."""
        self.assertTrue(BASE and os.path.isdir(BASE), "VS_BASE is set by the check")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.path.join(BASE, "src"),
               "PYTHONDONTWRITEBYTECODE": "1", "HOME": self.folder}
        done = subprocess.run([sys.executable, "-m", "toolhire", "--db", db, "--config", self.config] + list(argv),
                              env=env, cwd=self.folder, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def assert_upgrade(self):
        """A database of the version before is upgraded to what a new one is, and keeps what it held."""
        self.configure()
        old = self.path("before.db")
        self.run_base(old, "init")
        self.run_base(old, "group", "add", "drills")
        self.run_base(old, "tool", "add", "D9", "Old drill", "--group", "drills", "--day", "12.00", "--week", "48.00",
                      "--value", "199.00")
        customer = self.run_base(old, "customer", "add", "Old Customer")
        rental = re.search(r"\d+", self.run_base(old, "rental", "out", customer, "D9", "--date", "2026-05-04",
                                                 "--days", "3")).group(0)
        self.ok("init", db=old)
        self.ok("init")
        self.assertEqual(self.schema(old), self.schema())
        self.assertIn("Old Customer", self.ok("rental", "show", rental, db=old))

    def assert_schema_in_new_files(self):
        """The ticket touched no schema file that was there, and what it added to the database comes from new files."""
        then = os.path.join(BASE, SCHEMA_DIR)
        now = os.path.join(AFTER, SCHEMA_DIR)
        self.assertTrue(BASE and os.path.isdir(then), "VS_BASE is set by the check")
        for name in os.listdir(then):
            self.assertTrue(os.path.isfile(os.path.join(now, name)), "%s is gone" % name)
            self.assertEqual(self.read_text(os.path.join(now, name)), self.read_text(os.path.join(then, name)), name)
        last = max(int(name[:3]) for name in os.listdir(then) if name.endswith(".sql"))
        for name in set(os.listdir(now)) - set(os.listdir(then)):
            if name.endswith(".sql"):
                self.assertRegex(name, r"^\d{3}")
                self.assertGreater(int(name[:3]), last, name)
        self.configure()
        old = self.path("before.db")
        self.run_base(old, "init")
        after = self.schema_of(AFTER)
        before = self.schema(old)
        conn = sqlite3.connect(":memory:")
        try:
            for name in sorted(n for n in os.listdir(now) if n.endswith(".sql")):
                conn.executescript(self.read_text(os.path.join(now, name)))
            made = columns_of(conn)
        finally:
            conn.close()
        for table, columns in after.items():
            missing = columns - before.get(table, set()) - made.get(table, set())
            self.assertFalse(missing, "%s: %s is not made by a schema file" % (table, sorted(missing)))

    def schema_of(self, root):
        """The tables of a new database of the repo in a folder."""
        new = self.path("after.db")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": os.path.join(root, "src"),
               "PYTHONDONTWRITEBYTECODE": "1", "HOME": self.folder}
        done = subprocess.run([sys.executable, "-m", "toolhire", "--db", new, "--config", self.config, "init"], env=env,
                              cwd=self.folder, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return self.schema(new)

    def assert_exports_everything(self):
        self.ok("export", "json", self.path("all.json"))
        with open(self.path("all.json"), encoding="utf-8") as handle:
            content = json.load(handle)
        tables = self.schema()
        for table, columns in tables.items():
            self.assertIn(table, content)
            for record in content[table]:
                self.assertLessEqual(columns, set(record), table)
        other = self.path("other.db")
        self.ok("init", db=other)
        self.ok("import", "json", self.path("all.json"), db=other)
        for table in tables:
            self.assertEqual(sorted(self.rows(table, other)), sorted(self.rows(table)), table)

    # -- the files of the repo

    def repo_file(self, name, root=None):
        root = root or REPO
        self.assertTrue(root and os.path.isdir(root), "VS_REPO and VS_BASE are set by the check")
        with open(os.path.join(root, name), encoding="utf-8") as handle:
            return handle.read()

    def assert_changelog_line(self):
        def unreleased(text):
            return text.split("## [Unreleased]", 1)[-1].split("\n## ", 1)[0]
        old = set(unreleased(self.repo_file("CHANGELOG.md", BASE)).splitlines())
        now = self.repo_file("CHANGELOG.md")
        self.assertIn("## [Unreleased]", now)
        self.assertTrue([line for line in unreleased(now).splitlines() if line.strip() and line not in old])

    def assert_cli_page(self, *names):
        page = self.repo_file("docs/cli.md")
        for name in names:
            self.assertIn(name, page)


def columns_of(conn):
    names = [row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' "
                                            "AND name NOT LIKE 'sqlite_%' AND name != 'schema_files'")]
    return {name: {row[1] for row in conn.execute("PRAGMA table_info(%s)" % name)} for name in names}


__all__ = ["ShopCase", "EMAIL", "PHONE", "european", "json", "os", "re"]
