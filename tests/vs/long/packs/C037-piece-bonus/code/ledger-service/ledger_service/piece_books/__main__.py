import argparse
import sqlite3
import sys

from ledger_service.piece_books import statement, store


def reading(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="piece_books")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("close", help="the statements of last week, on a Monday")
    one.add_argument("--day", required=True)
    one.add_argument("--remit", required=True, help="the store of the lines")
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d statements\n" % len(statement.close(conn, reading(args.remit), args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
