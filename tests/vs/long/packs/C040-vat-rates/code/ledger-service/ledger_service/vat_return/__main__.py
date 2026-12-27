"""python3 -m ledger_service.vat_return --store FILE run --books books.db --day 2026-01-31"""
import argparse
import logging
import sys

from ledger_service.vat_return import run, store
from ledger_service.vat_books import store as book_store


def main(argv=None, out=sys.stdout):
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="vat_return")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="the nightly figures")
    one.add_argument("--books", required=True)
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    books = book_store.connect(args.books)
    out.write("%d entries\n" % run.add(conn, books))
    books.close()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
