"""Cards: authorised at once, captured when the webhook says so."""
import logging

log = logging.getLogger("card")

FUNDS_AT_ONCE = True


#+ 2025-04-24 card: the request to the provider
def request(order, return_url):
    return {"method": "card", "amount": order["amount_minor"], "reference": order["payment"],
            "return_url": return_url}
#-

#+ 2025-06-24 card: a second factor above the exemption limit
def needs_second_factor(amount_minor, low_risk):
    return amount_minor > 3000 or not low_risk
#-

#+ 2025-10-07 card: refuse an expired card before the call
def expired(month, year, today):
    return (year, month) < (today.year, today.month)
#-

#+ 2026-01-27 card: decline reasons a shopper can act on
RETRYABLE = frozenset(("insufficient_funds", "try_again_later"))


def advice(reason):
    return "try_again" if reason in RETRYABLE else "other_method"
#-
