"""python3 -m checkout_api.deal_prices --store FILE place|add|charge"""
import argparse
import sys

from checkout_api.deal_prices import price, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deal_prices")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("place", "a new order"), ("add", "more for an order")):
        one = sub.add_parser(name, help=text)
        one.add_argument("--order", required=True)
        one.add_argument("--at", required=True)
        one.add_argument("--basket", required=True, help="SKU=units, comma separated")
        if name == "place":
            one.add_argument("--shop", required=True)
            one.add_argument("--delivery", required=True)
    sub.add_parser("charge", help="take the money of a delivery day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        out.write("%d orders charged\n" % len(price.charge(conn, args.day)))
    else:
        basket = {sku: int(units) for sku, units in (pair.split("=") for pair in args.basket.split(","))}
        if args.command == "place":
            price.place(conn, args.order, args.shop, basket, args.at, args.delivery)
        else:
            price.add(conn, args.order, basket, args.at)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
