"""Month end adjustments, booked on the first day of a month."""
import logging

from ledger_service import book
from ledger_service.events import builders, publish

log = logging.getLogger("batch")


def run(conn, entries, period, send):
    log.info("month end run started period=%s entries=%d", period, len(entries))
    for entry in entries:
        book.write(conn, entry)
        publish.send(send, builders.booked_batch(entry, period), "batch")
    log.info("month end run finished period=%s", period)
