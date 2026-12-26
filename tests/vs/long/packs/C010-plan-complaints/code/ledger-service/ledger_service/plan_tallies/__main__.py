"""python3 -m ledger_service.plan_tallies --store FILE run --day 2026-01-21"""
import argparse
import json
import os
import sys

from ledger_service.plan_tallies import store, tally

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "plan_tallies.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_tallies")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the tallies of the days before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        cents = json.load(handle)["cents_per_drop"]
    out.write("%d tallies\n" % tally.run(conn, args.day, cents))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
