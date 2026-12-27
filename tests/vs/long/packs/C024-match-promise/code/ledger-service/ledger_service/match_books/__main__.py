"""python3 -m ledger_service.match_books --store FILE book --day 2026-01-31"""
import argparse
import sys

from ledger_service.match_books import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="match_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="what came in and is not booked").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d entries\n" % len(book.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
