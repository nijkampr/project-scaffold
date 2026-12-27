"""python3 -m settlement_worker.age_fees --store FILE charge --day 2026-01-31 --door FILE | collect --day 2026-01-31"""
import argparse
import json
import os
import sqlite3
import sys

from settlement_worker.age_fees import charge, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "age_fees.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="age_fees")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("charge", help="the charges for the visits of the day before")
    one.add_argument("--day", required=True)
    one.add_argument("--door", required=True)
    one = sub.add_parser("collect", help="the debit of a Wednesday")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "charge":
        with open(CONFIG, encoding="utf-8") as handle:
            cents = json.load(handle)["charge_cents"]
        door = sqlite3.connect(args.door)
        door.row_factory = sqlite3.Row
        out.write("%d charges\n" % len(charge.run(conn, door, args.day, cents)))
        door.close()
    else:
        out.write("%d collected\n" % len(charge.collect(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
