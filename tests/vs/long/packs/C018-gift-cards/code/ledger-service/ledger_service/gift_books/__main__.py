"""python3 -m ledger_service.gift_books --store FILE book --day 2026-01-31 --cards FILE --sales FILE"""
import argparse
import sqlite3
import sys

from . import book, store


def read_only(path):
    """The store of another service, to read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="gift_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    night = sub.add_parser("book", help="an entry for each move that has none")
    night.add_argument("--day", required=True)
    night.add_argument("--cards", required=True)
    night.add_argument("--sales", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d entries\n" % len(book.run(conn, read_only(args.cards), read_only(args.sales), args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
