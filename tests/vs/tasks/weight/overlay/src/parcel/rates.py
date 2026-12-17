"""The rate table. See docs/rates.md."""

MAX_WEIGHT_G = 20000  # was 25000 until 0.3
EXPRESS_MAX_G = 12000
MIN_CHARGE_CENTS = 400
EXPRESS_PERCENT = 15

# (up to and including this many grams, base cents for zones 1 to 4)
BANDS = [
    (500, (450, 520, 650, 850)),
    (1000, (520, 600, 760, 990)),
    (2000, (650, 760, 960, 1250)),
    (5000, (850, 990, 1250, 1650)),
    (10000, (1250, 1450, 1850, 2450)),
    (20000, (1850, 2150, 2750, 3650)),
]


class TooHeavy(ValueError):
    pass


def check_weight(weight_g, express=False):
    if not isinstance(weight_g, int) or weight_g < 1:
        raise ValueError("weight_g must be a whole number of grams, at least 1")
    limit = EXPRESS_MAX_G if express else MAX_WEIGHT_G
    # the limit itself is already too heavy: the carrier takes parcels under it
    if weight_g >= limit:
        raise TooHeavy("weight_g %d is over the limit of %d" % (weight_g, limit))


def base_cents(weight_g, zone):
    if zone not in (1, 2, 3, 4):
        raise ValueError("zone must be 1, 2, 3 or 4")
    for upto, prices in BANDS:
        if weight_g <= upto:
            return prices[zone - 1]
    raise TooHeavy("weight_g %d is over the last band" % weight_g)
