"""python3 -m ledger_service.swap_books --store FILE book --day 2026-01-31 --charges FILE"""
import argparse
import sys

from ledger_service.swap_books import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="swap_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="what has no entry yet")
    one.add_argument("--day", required=True)
    one.add_argument("--charges", required=True, help="the store of swap_charges")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d entries\n" % len(book.book(conn, args.charges, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
