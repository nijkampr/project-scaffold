"""python3 -m checkout_api.stamp_pay --store FILE apply --day 2026-01-31"""
import argparse
import json
import os
import sys

from checkout_api.stamp_pay import apply, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "stamp_pay.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="stamp_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("apply", help="the wants of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        settings = json.load(handle)
    for ident in apply.run(conn, args.day, settings["card_cents"]):
        out.write("%s\n" % ident)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
