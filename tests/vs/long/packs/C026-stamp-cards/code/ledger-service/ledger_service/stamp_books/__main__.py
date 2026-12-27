"""python3 -m ledger_service.stamp_books --store FILE book --day 2026-01-31"""
import argparse
import sys

from ledger_service.stamp_books import book, statement, store

def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="stamp_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="what came in before a day").add_argument("--day", required=True)
    sub.add_parser("statement", help="the statements of a Monday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    made = book.run(conn, args.day) if args.command == "book" else statement.close(conn, args.day)
    out.write("%d made\n" % len(made))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
