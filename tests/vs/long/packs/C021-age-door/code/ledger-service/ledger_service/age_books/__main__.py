"""python3 -m ledger_service.age_books --store FILE book --day 2026-01-31 --refunds FILE | statement --day 2026-02-02"""
import argparse
import sqlite3
import sys

from ledger_service.age_books import book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="age_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="the entries for the refunds")
    one.add_argument("--day", required=True)
    one.add_argument("--refunds", required=True)
    one = sub.add_parser("statement", help="the statements of a Monday")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        refunds = sqlite3.connect(args.refunds)
        refunds.row_factory = sqlite3.Row
        out.write("%d entries\n" % len(book.run(conn, refunds, args.day)))
        refunds.close()
    else:
        out.write("%d statements\n" % len(statement.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
