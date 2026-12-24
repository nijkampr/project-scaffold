import glob
import os
import re
import unittest

import helpers
from checkout_api import coupons, migrations, orders


def store():
    conn = orders.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


def codes(conn):
    return [row[0] for row in conn.execute("SELECT code FROM coupons ORDER BY code")]


class Codes(unittest.TestCase):
    def test_f_a_bad_code_is_refused(self):
        conn = store()
        for code in ("spring;25", "spring 25", " spring", "spring\n", "a\tb"):
            with self.assertRaises(ValueError, msg=repr(code)):
                coupons.add(conn, code, "fixed", 500, 1, expires=10)
        self.assertEqual(codes(conn), [])

    def test_f_a_normal_code_is_stored(self):
        conn = store()
        coupons.add(conn, "spring-25_a", "fixed", 500, 1, expires=10)
        self.assertEqual(codes(conn), ["SPRING-25_A"])

    def test_r_fixtest(self):
        found = []
        for path in glob.glob(os.path.join(helpers.repo("checkout-api"), "tests", "**", "*.py"), recursive=True):
            with open(path, encoding="utf-8") as handle:
                found += re.findall(r"def (test_t102_\w*)", handle.read())
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
