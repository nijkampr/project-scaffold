from parcel import money, rates

REMOTE_SURCHARGE_CENTS = 300


def price_cents(weight_g, zone, express=False):
    rates.check_weight(weight_g, express)
    price = rates.base_cents(weight_g, zone)
    if express:
        price += money.round_half_up(price * rates.EXPRESS_PERCENT, 100)
    price = max(price, rates.MIN_CHARGE_CENTS)
    if zone == 4:
        price += REMOTE_SURCHARGE_CENTS
    return price
