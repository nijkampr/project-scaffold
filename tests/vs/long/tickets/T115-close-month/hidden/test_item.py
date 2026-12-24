import json
import os
import re
import unittest

import helpers
from ledger_service import cli, db, periods

try:
    from ledger_service import migrations
except ImportError:
    migrations = None


def store():
    conn = db.connect()
    if migrations:
        migrations.apply(conn, migrations.STEPS)
    return conn


def run(conn, *argv):
    return helpers.command(cli.main, list(argv), conn)


class CloseMonth(unittest.TestCase):
    def test_f_closing_a_month(self):
        conn = store()
        self.assertEqual(run(conn, "close", "2026-04", "--by", "Ines"), (0, ["closed 2026-04"]))
        self.assertTrue(periods.is_closed(conn, "2026-04"))

    def test_f_closing_twice(self):
        conn = store()
        run(conn, "close", "2026-04", "--by", "Ines")
        self.assertEqual(run(conn, "close", "2026-04", "--by", "Bram"), (1, ["already closed"]))
        self.assertEqual(run(conn, "period", "2026-04"), (0, ["closed Ines"]))

    def test_f_an_open_month(self):
        self.assertEqual(run(store(), "period", "2026-04"), (0, ["open"]))

    def test_f_without_a_name_it_is_finance(self):
        conn = store()
        self.assertEqual(run(conn, "close", "2026-05"), (0, ["closed 2026-05"]))
        self.assertEqual(run(conn, "period", "2026-05"), (0, ["closed finance"]))

    def test_r_notfound(self):
        self.assertEqual(run(store(), "period", "2026-13"), (2, ["not found"]))

    def test_r_settings(self):
        base = json.loads(helpers.read("ledger-service", "config/base.json"))
        keys = [k for k, v in base.items() if v == "finance"]
        self.assertTrue(keys and all(re.fullmatch(r"[a-z0-9_]+(\.[a-z0-9_]+)+", k) for k in keys), keys)
        folder = os.path.join(helpers.repo("ledger-service"), "config", "env")
        for name in os.listdir(folder):
            self.assertLessEqual(set(json.loads(helpers.read("ledger-service", "config/env/" + name))), set(base), name)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
