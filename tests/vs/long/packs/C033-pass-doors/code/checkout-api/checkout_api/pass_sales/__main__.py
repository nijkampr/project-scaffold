"""python3 -m checkout_api.pass_sales --store FILE sell --pass PS-1 --member M-1 --plan month --at 2026-01-31T10:00:00Z"""
import argparse
import json
import os
import sys

from checkout_api.pass_sales import sell, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_sales.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_sales")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("sell", help="a pass that was paid, prints the message for the checkout")
    one.add_argument("--pass", required=True)
    one.add_argument("--member", required=True)
    one.add_argument("--plan", required=True)
    one.add_argument("--at", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "sell":
        message = sell.sell(conn, getattr(args, "pass"), args.member, args.plan, args.at, settings())
        out.write(json.dumps(message) + "\n")
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
