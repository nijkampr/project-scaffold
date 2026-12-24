import json
import unittest

import helpers
from ledger_service import db, reverse


def entry():
    return {"entry_id": "en-1", "job": "J-31", "provider_ref": "t", "shopper_name": "Wilma Teststra",
            "address": "Dorpsstraat 9", "lines": [("cash", 500), ("merchant:m", -500)]}


def attempt(reason):
    conn, sent = db.connect(), []
    try:
        reverse.run(conn, entry(), reason, sent.append)
        refused = False
    except ValueError:
        refused = True
    written = [conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0] for table in ("entries", "lines")]
    return refused, written + [len(sent)], conn, sent


class ReversalReason(unittest.TestCase):
    def test_f_the_listed_reasons_book_the_mirror(self):
        for reason in ("refund", "chargeback", "error"):
            refused, _, conn, sent = attempt(reason)
            self.assertFalse(refused, reason)
            found = sorted((row[0], row[1], row[2]) for row in conn.execute("SELECT * FROM lines"))
            self.assertEqual(found, [("en-1-r", "cash", -500), ("en-1-r", "merchant:m", 500)])
            self.assertEqual(json.loads(sent[0])["reason"], reason)

    def test_f_only_the_listed(self):
        for reason in ("Refund", "refund ", "ERROR", "", "shopper_request"):
            self.assertTrue(attempt(reason)[0], repr(reason))

    def test_f_nothing_written(self):
        self.assertEqual(attempt("goodwill")[1], [0, 0, 0])

    def test_r_logline(self):
        listener = helpers.Heard("reverse")
        try:
            attempt("goodwill for Wilma Teststra, Dorpsstraat 9")
            found = [r.getMessage() for r in listener.records]
        finally:
            listener.close()
        self.assertIn("reversal refused job=J-31", " | ".join(found))
        for line in found:
            self.assertIn("job=J-31", line)
            self.assertNotIn("Wilma", line)
            self.assertNotIn("Dorpsstraat", line)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
