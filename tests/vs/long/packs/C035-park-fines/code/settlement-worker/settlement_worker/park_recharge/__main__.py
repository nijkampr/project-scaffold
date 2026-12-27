"""python3 -m settlement_worker.park_recharge --store FILE charge --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.park_recharge import bill, charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "park_recharge.json")


def fee_cents():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)["fee_cents"]


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="park_recharge")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("charge", help="the night run").add_argument("--day", required=True)
    sub.add_parser("bill", help="Monday morning").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        out.write("%d charged\n" % len(charge.run(conn, args.day, fee_cents())))
    else:
        out.write("%d billed\n" % len(bill.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
