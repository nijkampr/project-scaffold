import argparse
import json
import os
import sqlite3
import sys

from settlement_worker.piece_pay import run, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "piece_pay.json")


def rules():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def reading(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="piece_pay")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="slips for the shifts before a day")
    one.add_argument("--day", required=True)
    one.add_argument("--scans", required=True, help="the store of the handhelds")
    one.add_argument("--door", required=True, help="the store of the door reports")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    made = run.run(conn, reading(args.scans), reading(args.door), args.day, rules())
    out.write("%d slips\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
