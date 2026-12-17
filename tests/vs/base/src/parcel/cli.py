import sys

from parcel import money, quote


def main(argv):
    try:
        if len(argv) < 3 or argv[0] != "quote":
            raise ValueError("usage: quote <weight_g> <zone> [--express]")
        cents = quote.price_cents(int(argv[1]), int(argv[2]), "--express" in argv[3:])
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    print(money.fmt(cents))
    return 0
