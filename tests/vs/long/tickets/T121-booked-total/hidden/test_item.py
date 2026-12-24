import os
import re
import unittest

import helpers
from ledger_service import batch, book, db, migrations


def entry(number, amount):
    return {"entry_id": "en-%d" % number, "job": "J-%d" % number, "provider_ref": "t-%d" % number,
            "lines": [("cash", amount), ("merchant:m", 10 - amount), ("fee:platform", -10)]}


def finished(entries, booked=()):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    for one in booked:
        book.write(conn, one)
    listener = helpers.Heard("batch")
    try:
        batch.run(conn, [dict(e) for e in entries], "2026-05", lambda body: None)
        return [r.getMessage() for r in listener.records if r.getMessage().startswith("month end run finished")]
    finally:
        listener.close()


class BookedTotal(unittest.TestCase):
    def test_f_the_total(self):
        three = [entry(1, 100), entry(2, 200), entry(3, 300)]
        found = finished(three, booked=[entry(1, 100)])
        self.assertEqual([line.split("total=")[-1] for line in found], ["500"])

    def test_f_the_line_starts_as_before(self):
        found = finished([entry(1, 100)])
        self.assertEqual([line.split(" total=")[0] for line in found], ["month end run finished period=2026-05"])

    def test_r_money(self):
        big = 2 ** 53 + 1  # a float cannot hold it
        found = finished([entry(1, big), entry(2, big)])
        self.assertEqual([line.split("total=")[-1] for line in found], [str(2 * big)])

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder)
                 if name.endswith(".py") and re.search(r"def test_t121", helpers.read("ledger-service", "tests/" + name))]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
