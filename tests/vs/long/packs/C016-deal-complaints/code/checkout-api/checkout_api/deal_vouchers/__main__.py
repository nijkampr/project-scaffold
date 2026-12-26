"""python3 -m checkout_api.deal_vouchers --store FILE ask|charge"""
import argparse
import json
import os
import sys

from checkout_api.deal_vouchers import store, take

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "deal_vouchers.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deal_vouchers")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("ask", help="a code typed for an order")
    for name in ("--order", "--code", "--at", "--delivery"):
        one.add_argument(name, required=True)
    one.add_argument("--goods", type=int, required=True)
    sub.add_parser("charge", help="settle the codes of a delivery day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        out.write("%d orders\n" % len(take.charge(conn, args.day)))
    else:
        with open(CONFIG, encoding="utf-8") as handle:
            minimum = json.load(handle)["min_cents"]
        out.write("%d cents\n" % take.ask(conn, args.order, args.code, args.goods, args.at, args.delivery, minimum))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
