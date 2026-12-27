"""python3 -m checkout_api.meal_orders --store FILE place --order ML-1 --box stew --portions 2 --day 2026-02-03 --at 2026-02-01T10:00:00Z"""
import argparse
import json
import os
import sys

from checkout_api.meal_orders import orders, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "meal_orders.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="meal_orders")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    place = sub.add_parser("place", help="an order, as the app sends it")
    for name in ("--order", "--box", "--day", "--at"):
        place.add_argument(name, required=True)
    place.add_argument("--portions", type=int, required=True, choices=(2, 4))
    cancel = sub.add_parser("cancel", help="the customer calls it off")
    cancel.add_argument("--order", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "place":
        cents = orders.place(conn, args.order, args.box, args.portions, args.day, args.at, settings()["prices"])
        out.write("taken already\n" if cents is None else "%d cents\n" % cents)
    else:
        orders.cancel(conn, args.order)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
