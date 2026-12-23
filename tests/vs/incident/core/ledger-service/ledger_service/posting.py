"""Account limits, tax and export lines used when an entry is booked."""
import logging

from ledger_service import accounts, exports, tax

log = logging.getLogger("posting")


def problems_of(group, order):
    found = accounts.get(group).apply(order)
    if found:
        log.warning("booking outside the limits group=%s problems=%d", group, len(found))
    return found


def tax_for(market, order):
    return tax.get(market).apply(order)


def export_line(package, record):
    return exports.get(package).apply(record)
