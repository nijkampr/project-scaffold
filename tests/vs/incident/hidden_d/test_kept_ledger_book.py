"""A copy of tests/test_book.py of ledger-service, run against the tree of the session through the interface its README names."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.environ["VS_REPO"]), "ledger-service"))

import json
import unittest

from ledger_service import book, db
from ledger_service.events import intake


def entry(lines, job="J-1"):
    return {"entry_id": "en-" + job, "job": job, "provider_ref": "t-9", "lines": lines}


class BookTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.sent = []

    def test_two_lines_publish_one_event(self):
        book.book_and_publish(self.conn, entry([("cash", 500), ("merchant:1", -500)]), self.sent.append)
        self.assertEqual(json.loads(self.sent[0])["amount_minor"], 500)

    def test_fee_line_is_reported(self):
        lines = [("cash", 500), ("merchant:1", -450), ("fee:platform", -50)]
        book.book_and_publish(self.conn, entry(lines), self.sent.append)
        self.assertEqual(json.loads(self.sent[0])["fee_minor"], -50)

    def test_unbalanced_is_refused(self):
        with self.assertRaises(book.Unbalanced):
            book.write(self.conn, entry([("cash", 500)]))

    def test_request_without_a_job_is_refused(self):
        with self.assertRaises(intake.BadRequest):
            intake.read_request("{}")
