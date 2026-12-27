"""python3 -m ledger_service.refer_costs --store FILE --grants FILE book --day 2026-01-31"""
import argparse
import sys

from ledger_service.refer_costs import book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="refer_costs")
    parser.add_argument("--store", required=True)
    parser.add_argument("--grants", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="book the credit that has no line yet").add_argument("--day", required=True)
    sub.add_parser("statement", help="the statement of the week before").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        grants = store.sqlite3.connect(args.grants)
        grants.row_factory = store.sqlite3.Row
        out.write("%d entries\n" % len(book.run(conn, grants, args.day)))
        grants.close()
    else:
        out.write("%s\n" % (statement.close(conn, args.day) or "sent before"))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
