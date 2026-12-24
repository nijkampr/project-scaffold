"""Book the mirror of an entry when a payment is refunded."""
import logging

from ledger_service import book
from ledger_service.events import builders, publish

log = logging.getLogger("reverse")


def run(conn, entry, reason, send):
    mirrored = dict(entry, entry_id=entry["entry_id"] + "-r",
                    lines=[(account, -amount) for account, amount in entry["lines"]])
    book.write(conn, mirrored)
    log.info("reversal booked job=%s entry=%s", entry["job"], mirrored["entry_id"])
    publish.send(send, builders.reversed_entry(mirrored, reason))
