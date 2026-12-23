"""Instant bank payments: the shopper approves at their bank, funds are certain at once."""
import logging

log = logging.getLogger("instant")

FUNDS_AT_ONCE = True

#+ 2025-05-07 instant: banks a shopper can pick
BANKS = {"nl": ("noordbank", "kadebank", "polderbank"), "be": ("kadebank", "leiebank")}


def banks(market):
    return BANKS.get(market, ())
#-

#+ 2025-05-14 instant: the request carries the chosen bank
def request(order, return_url, bank=None):
    body = {"method": "instant", "amount": order["amount_minor"], "reference": order["payment"],
            "return_url": return_url}
    if bank:
        body["bank"] = bank
    return body
#-

#+ 2025-08-05 instant: an approval expires after a quarter of an hour
def approval_expired(asked_at, now, limit_seconds=900):
    return now - asked_at > limit_seconds
#-

#+ 2025-12-16 instant: hide a bank that is down
def available(market, down):
    return tuple(bank for bank in banks(market) if bank not in down)
#-
