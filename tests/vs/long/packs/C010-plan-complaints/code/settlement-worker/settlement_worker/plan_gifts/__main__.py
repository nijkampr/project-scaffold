"""python3 -m settlement_worker.plan_gifts --store FILE run --day 2026-01-21"""
import argparse
import json
import os
import sys

from settlement_worker.plan_gifts import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "plan_gifts.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="plan_gifts")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="the refunds of the gifts that were handed in").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        period = json.load(handle)["period_days"]
    for gift, cents in run.run(conn, args.day, period):
        out.write("%s %d cents\n" % (gift, cents))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
