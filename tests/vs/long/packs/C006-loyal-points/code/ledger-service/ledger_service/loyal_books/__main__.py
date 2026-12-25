"""python3 -m ledger_service.loyal_books --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.loyal_books import book, statement, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "loyal_books.json")


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="loyal_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("feed", help="grants, one JSON object per line").add_argument("--file", required=True)
    sub.add_parser("run", help="book what came in before a day").add_argument("--day", required=True)
    sub.add_parser("close", help="the statements of a Monday").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "feed":
        with open(args.file, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    book.take(conn, json.loads(line))
    elif args.command == "run":
        with open(CONFIG, encoding="utf-8") as handle:
            per_point = json.load(handle)["cents_per_point"]
        out.write("%d entries\n" % len(book.run(conn, args.day, per_point)))
    else:
        out.write("%d statements\n" % len(statement.close(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
