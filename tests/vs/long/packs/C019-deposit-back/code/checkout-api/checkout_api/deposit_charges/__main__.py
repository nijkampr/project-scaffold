"""python3 -m checkout_api.deposit_charges --store FILE charge --day 2026-01-31"""
import argparse
import json
import os
import sys

from checkout_api.deposit_charges import charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "deposit_charges.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="deposit_charges")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("charge", help="what was delivered before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        rates = json.load(handle)["cents"]
    for row in charge.run(conn, args.day, rates):
        out.write("%s %s %d cents\n" % (row["id"], row["order_no"], row["cents"]))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
