"""python3 -m ledger_service.pass_shares --store FILE book --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.pass_shares import book, statement, store

CONFIG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config",
                      "pass_shares.json")


def settings():
    with open(CONFIG, encoding="utf-8") as handle:
        return json.load(handle)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pass_shares")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book", help="the shares of the orders of before a day")
    one.add_argument("--day", required=True)
    one = sub.add_parser("statement", help="the statements of the week before a Monday")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "book":
        out.write("%d entries\n" % len(book.run(conn, args.day, settings()["share_cents"])))
    elif args.command == "statement":
        out.write("%d statements\n" % len(statement.close(conn, args.day)))
    conn.commit()
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
