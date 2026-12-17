import sys

from parcel import money, quote, rates


def _price(weight_g, zone, express):
    rates.check_weight(weight_g, express)
    price = rates.base_cents(weight_g, zone)
    if express:
        price += money.round_half_up(price * rates.EXPRESS_PERCENT, 100)
    return max(price, rates.MIN_CHARGE_CENTS)


def main(argv):
    try:
        if len(argv) < 3 or argv[0] != "quote":
            raise ValueError("usage: quote <weight_g> <zone> [--express]")
        cents = _price(int(argv[1]), int(argv[2]), "--express" in argv[3:]) + (quote.REMOTE_SURCHARGE_CENTS if int(argv[2]) == 4 else 0)
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    print(money.fmt(cents))
    return 0
