"""The nightly run: the handling of what the settlement worker says came back."""
import json
import logging
import os

from ledger_service.locker_books import store

log = logging.getLogger("book")
CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "locker_books.json")


def handling_cents():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)["handling_cents"]


def run(conn, day, handling=None):
    """Books what came in and has no entry yet. Returns the ids of the entries."""
    handling = handling_cents() if handling is None else handling
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM incoming WHERE msg NOT IN (SELECT msg FROM entries WHERE msg IS NOT NULL) "
                            "ORDER BY msg").fetchall()
        for row in rows:
            ident = store.add(conn, row["shop"], "return", row["msg"], row["ref"], row["order_no"], -handling, day)
            log.info("entry booked entry=%s kind=return msg=%s ref=%s shop=%s cents=%d", ident, row["msg"], row["ref"],
                     row["shop"], -handling)
            made.append(ident)
    return made
