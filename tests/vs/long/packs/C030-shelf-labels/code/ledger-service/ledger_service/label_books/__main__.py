"""python3 -m ledger_service.label_books --store FILE book --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.label_books import book, statement, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "label_books.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="label_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (("book", "the entries of the messages of before a day"), ("statements", "the week before a Monday")):
        sub.add_parser(name, help=text).add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        with open(CONFIG, encoding="utf-8") as handle:
            cents = json.load(handle)["cents_per_price"]
        out.write("%d entries\n" % len(book.run(conn, args.day, cents)))
    else:
        out.write("%d statements\n" % len(statement.close(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
