"""python3 -m ledger_service.damage_books --store FILE book --day 2026-01-31 --claims FILE --replies FILE"""
import argparse
import sqlite3
import sys

from ledger_service.damage_books import book, statement, store


def read(path):
    """The store of another module, to be read."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="damage_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="what has no entry yet")
    for name in ("--day", "--claims", "--replies"):
        one.add_argument(name, required=True)
    sub.add_parser("close", help="the statements of a Monday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d entries\n" % len(book.run(conn, read(args.claims), read(args.replies), args.day)))
    else:
        out.write("%d statements\n" % statement.close(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
