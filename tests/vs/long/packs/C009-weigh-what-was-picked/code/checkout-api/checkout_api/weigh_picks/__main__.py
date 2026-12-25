"""python3 -m checkout_api.weigh_picks --store FILE close --day 2026-01-31"""
import argparse
import json
import os
import sys

from checkout_api.weigh_picks import close, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "weigh_picks.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="weigh_picks")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("close", help="the vouchers for the short lines of a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    conn = store.connect(args.store)
    for ident in close.run(conn, args.day, config["short_permille"], config["short_cents"]):
        out.write("%s\n" % ident)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
