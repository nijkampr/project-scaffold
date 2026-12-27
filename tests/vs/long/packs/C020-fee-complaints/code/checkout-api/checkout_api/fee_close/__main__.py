"""python3 -m checkout_api.fee_close --store FILE close --day 2026-01-31"""
import argparse
import json
import os
import sys

from checkout_api.fee_close import close, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "fee_close.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="fee_close")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("close", help="the price of the orders of tomorrow").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    conn = store.connect(args.store)
    out.write("%d closed\n" % len(close.run(conn, args.day, config["rates"])))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
