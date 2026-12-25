"""python3 -m settlement_worker.loyal_vouchers --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from settlement_worker.loyal_vouchers import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "loyal_vouchers.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="loyal_vouchers")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="lapse the vouchers that are a year old").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        days = json.load(handle)["days"]
    out.write("%d lapsed\n" % len(run.run(conn, args.day, days)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
