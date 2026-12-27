"""python3 -m ledger_service.pause_books --store PATH run --day DAY --fees PATH --standing PATH"""
import argparse
import sqlite3
import sys

from ledger_service.pause_books import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pause_books")
    parser.add_argument("--store", required=True)
    one = parser.add_subparsers(dest="command", required=True).add_parser("run")
    one.add_argument("--day", required=True)
    one.add_argument("--fees", required=True)
    one.add_argument("--standing", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    others = [sqlite3.connect(path) for path in (args.fees, args.standing)]
    for other in others:
        other.row_factory = sqlite3.Row
    book.book(conn, others[0], others[1], args.day)
    for other in others:
        other.close()
    conn.commit()
    conn.close()
    out.write("done\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
