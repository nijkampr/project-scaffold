"""The lines a shopper is about to pay for."""
import logging

from checkout_api import money

log = logging.getLogger("basket")

MAX_LINES = 200


class BasketError(ValueError):
    pass


#+ 2025-04-23 basket: lines with a quantity and a price
def line(sku, quantity, unit_minor, weight_grams=0):
    if quantity < 1:
        raise BasketError("quantity of %s" % sku)
    if unit_minor < 0:
        raise BasketError("price of %s" % sku)
    return {"sku": sku, "quantity": quantity, "unit_minor": unit_minor, "weight_grams": weight_grams}


def total(lines):
    return sum(item["quantity"] * item["unit_minor"] for item in lines)
#-

#+ 2025-05-13 basket: the same article twice becomes one line
def merged(lines):
    found = {}
    for item in lines:
        key = (item["sku"], item["unit_minor"])
        if key in found:
            found[key] = dict(found[key], quantity=found[key]["quantity"] + item["quantity"])
        else:
            found[key] = dict(item)
    return list(found.values())
#-

#+ 2025-07-15 basket: refuse a basket that is too long
def checked(lines):
    result = merged(lines)
    if not result:
        raise BasketError("empty")
    if len(result) > MAX_LINES:
        log.info("basket refused lines=%d", len(result))
        raise BasketError("too many lines")
    return result
#-

#+ 2025-09-23 basket: the parcel weight decides which carriers are offered
def weight(lines):
    return sum(item["quantity"] * item["weight_grams"] for item in lines)


def item_count(lines):
    return sum(item["quantity"] for item in lines)
#-

#+ 2026-02-03 basket: a short text for the statement of the shopper
def summary(lines, currency="EUR"):
    count = sum(item["quantity"] for item in lines)
    return "%d items, %s" % (count, money.display(total(lines), currency))
#-
