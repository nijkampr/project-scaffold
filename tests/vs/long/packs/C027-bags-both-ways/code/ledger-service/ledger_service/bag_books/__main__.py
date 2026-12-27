"""python3 -m ledger_service.bag_books --store FILE book --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.bag_books import book, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "bag_books.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bag_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("book", help="book what came in of before a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)
    out.write("%d entries\n" % len(book.run(conn, args.day, config["levy_cents"])))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
