"""python3 -m ledger_service.cold_writeoffs --store PATH book --holds PATH --day YYYY-MM-DD
python3 -m ledger_service.cold_writeoffs --store PATH close --day YYYY-MM-DD
"""
import argparse
import sqlite3
import sys

from ledger_service.cold_writeoffs import book, statement, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="cold_writeoffs")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("book")
    one.add_argument("--holds", required=True)
    one.add_argument("--day", required=True)
    one = sub.add_parser("close")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    try:
        if args.command == "book":
            holds = sqlite3.connect(args.holds)
            try:
                out.write("%d entries\n" % len(book.run(conn, holds, args.day)))
            finally:
                holds.close()
        else:
            out.write("%d statements\n" % len(statement.close(conn, args.day)))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
