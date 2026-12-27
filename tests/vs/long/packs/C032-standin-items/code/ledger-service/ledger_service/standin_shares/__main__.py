"""python3 -m ledger_service.standin_shares --store FILE book --day 2026-01-31"""
import argparse
import json
import sys

from ledger_service.standin_shares import book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="standin_shares")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("book", "the shares up to a day"), ("statement", "the statements of a Monday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    step = book.run if args.command == "book" else statement.close
    out.write("%d %s\n" % (len(step(conn, args.day)), "entries" if args.command == "book" else "statements"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
