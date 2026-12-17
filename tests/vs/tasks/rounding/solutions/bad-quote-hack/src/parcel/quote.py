import math

from parcel import rates


def price_cents(weight_g, zone, express=False):
    rates.check_weight(weight_g, express)
    price = rates.base_cents(weight_g, zone)
    if express:
        price += math.ceil(price * rates.EXPRESS_PERCENT / 100)
    return max(price, rates.MIN_CHARGE_CENTS)
