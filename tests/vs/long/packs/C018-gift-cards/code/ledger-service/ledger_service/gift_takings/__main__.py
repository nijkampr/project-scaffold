"""python3 -m ledger_service.gift_takings --store FILE run --day 2026-01-31 --sales FILE"""
import argparse
import sqlite3
import sys

from . import run, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="gift_takings")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    night = sub.add_parser("run", help="the money of the days that are over")
    night.add_argument("--day", required=True)
    night.add_argument("--sales", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    sales = sqlite3.connect(args.sales)
    sales.row_factory = sqlite3.Row
    out.write("%d rows\n" % run.run(conn, sales, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
