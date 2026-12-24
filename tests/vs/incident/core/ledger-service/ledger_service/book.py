"""Write a booking. The lines of an entry add up to zero."""
import logging

from ledger_service import posting
from ledger_service.events import builders, publish

log = logging.getLogger("book")


class Unbalanced(Exception):
    pass


def write(conn, entry):
    total = sum(amount for _, amount in entry["lines"])
    if total != 0:
        log.error("unbalanced entry job=%s off=%d", entry["job"], total)
        raise Unbalanced(entry["job"])
    posting.outside_limits(entry["lines"])
    conn.execute("INSERT INTO entries VALUES (?, ?, ?)", (entry["entry_id"], entry["job"], entry["provider_ref"]))
    conn.executemany("INSERT INTO lines VALUES (?, ?, ?)",
                     [(entry["entry_id"], account, amount) for account, amount in entry["lines"]])
    log.info("booked job=%s entry=%s lines=%d", entry["job"], entry["entry_id"], len(entry["lines"]))


def book_and_publish(conn, entry, send):
    write(conn, entry)
    build = builders.booked_split if len(entry["lines"]) > 2 else builders.booked_single
    publish.send(send, build(entry))
