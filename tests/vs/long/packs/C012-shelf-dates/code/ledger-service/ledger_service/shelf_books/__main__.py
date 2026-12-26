"""python3 -m ledger_service.shelf_books --store FILE book --day 2026-01-31 --credits FILE"""
import argparse
import sqlite3
import sys

from ledger_service.shelf_books import book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="shelf_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="the entries for new credits and write-offs")
    one.add_argument("--day", required=True)
    one.add_argument("--credits", required=True, help="the store of the credits")
    sub.add_parser("close", help="the statements of the week before a Monday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        credits = sqlite3.connect(args.credits)
        credits.row_factory = sqlite3.Row
        out.write("%d entries\n" % len(book.run(conn, args.day, credits)))
    else:
        out.write("%d statements\n" % len(statement.close(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
