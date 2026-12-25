"""python3 -m ledger_service.weigh_fees --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.weigh_fees import charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "weigh_fees.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="weigh_fees")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="charge the fees of the orders settled up to a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    with open(CONFIG, encoding="utf-8") as handle:
        cents = json.load(handle)["fee_cents"]
    conn = store.connect(args.store)
    out.write("%d orders\n" % len(charge.run(conn, args.day, cents)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
