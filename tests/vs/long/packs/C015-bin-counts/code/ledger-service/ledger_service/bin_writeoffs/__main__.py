"""python3 -m ledger_service.bin_writeoffs --store FILE book --day 2026-01-31"""
import argparse
import sys

from ledger_service.bin_writeoffs import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bin_writeoffs")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="books the lines of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d entries\n" % len(book.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
