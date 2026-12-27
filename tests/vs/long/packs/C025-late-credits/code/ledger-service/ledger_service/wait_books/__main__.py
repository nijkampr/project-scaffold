"""python3 -m ledger_service.wait_books --store FILE book --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.wait_books import book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="wait_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="book what came in").add_argument("--day", required=True)
    sub.add_parser("close", help="the statements of a Monday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d entries\n" % len(book.run(conn, args.day)))
    else:
        out.write("%d statements\n" % len(statement.close(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
