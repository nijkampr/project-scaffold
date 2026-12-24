"""Bank transfers: the provider confirms first, the funds arrive days later."""
import logging

log = logging.getLogger("transfer")

FUNDS_AT_ONCE = False


#+ 2025-05-21 transfer: a reference the shopper types at their bank
def reference(order_id):
    digits = str(int(order_id.split("_")[-1], 16))[-10:].rjust(10, "0")
    check = 97 - int(digits) % 97
    return "%02d%s" % (check, digits)


def valid_reference(text):
    return len(text) == 12 and text.isdigit() and (int(text[2:]) + int(text[:2])) % 97 == 0
#-

#+ 2025-05-28 transfer: the request names the reference
def request(order, return_url):
    return {"method": "transfer", "amount": order["amount_minor"], "reference": order["payment"],
            "remittance": reference(order["order_id"]), "return_url": return_url}
#-

#+ 2025-10-06 transfer: wait for the funds instead of failing the order after a day
def give_up(asked_at, now, limit_days=7):
    return now - asked_at > limit_days * 86400
#-

#+ 2026-02-10 transfer: an amount that differs is not the order
def matches(order, received_minor):
    return received_minor == order["amount_minor"]
#-
