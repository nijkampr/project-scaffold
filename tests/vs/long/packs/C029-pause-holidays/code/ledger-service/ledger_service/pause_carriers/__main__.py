"""python3 -m ledger_service.pause_carriers --store PATH run --day DAY --fees PATH --standing PATH
python3 -m ledger_service.pause_carriers --store PATH invoice --day DAY"""
import argparse
import sqlite3
import sys

from ledger_service.pause_carriers import book, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="pause_carriers")
    parser.add_argument("--store", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("run")
    one.add_argument("--day", required=True)
    one.add_argument("--fees", required=True)
    one.add_argument("--standing", required=True)
    commands.add_parser("invoice").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "invoice":
        book.invoice(conn, args.day)
    else:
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
