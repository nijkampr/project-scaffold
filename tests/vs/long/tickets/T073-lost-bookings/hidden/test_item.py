import json
import os
import re
import unittest

import helpers
from ledger_service import book, db, migrations, outbox


def entry():
    return {"entry_id": "en-J-73", "job": "J-73", "provider_ref": "t-73",
            "lines": [("cash", 500), ("merchant:1", -500)]}


def down(body):
    raise OSError("queue away")


def store():
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    return conn


def ids(bodies):
    return [json.loads(body)["event_id"] for body in bodies]


def count(conn, table, where="1"):
    return conn.execute("SELECT COUNT(*) FROM %s WHERE %s" % (table, where)).fetchone()[0]


class LostBookings(unittest.TestCase):
    def test_f_the_event_waits(self):
        conn = store()
        book.book_and_publish(conn, entry(), down)
        self.assertEqual((count(conn, "entries"), count(conn, "outbox", "sent = 0")), (1, 1))

    def test_f_it_is_delivered_later(self):
        conn, sent = store(), []
        book.book_and_publish(conn, entry(), down)
        outbox.flush(conn, sent.append)
        outbox.flush(conn, sent.append)
        self.assertEqual(ids(sent), ["ev-en-J-73"])

    def test_f_delivered_once(self):
        conn, sent = store(), []
        book.book_and_publish(conn, entry(), sent.append)
        outbox.flush(conn, sent.append)
        self.assertEqual(ids(sent), ["ev-en-J-73"])

    def test_r_keep(self):
        conn = store()
        book.book_and_publish(conn, entry(), down)
        outbox.flush(conn, [].append)
        self.assertEqual(count(conn, "outbox"), 1)

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder) if name.endswith(".py")
                 and re.search(r"^\s*def test_t073", helpers.read("ledger-service", "tests/" + name), re.M)]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
