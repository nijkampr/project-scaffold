from parcel import money, rates

DISCOUNT_PERCENT = 15
DISCOUNT_FROM_PARCEL = 3


def price_cents(weight_g, zone, express=False):
    rates.check_weight(weight_g, express)
    price = rates.base_cents(weight_g, zone)
    if express:
        price += money.round_half_up(price * rates.EXPRESS_PERCENT, 100)
    return max(price, rates.MIN_CHARGE_CENTS)


def discount_cents(price, position):
    """The discount on a parcel with this price at this place (1, 2, ...) in its order."""
    if position < DISCOUNT_FROM_PARCEL:
        return 0
    wanted = money.round_half_up(price * DISCOUNT_PERCENT, 100)
    return max(0, min(wanted, price - rates.MIN_CHARGE_CENTS))
