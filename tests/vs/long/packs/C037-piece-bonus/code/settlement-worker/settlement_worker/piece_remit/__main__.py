import argparse
import sqlite3
import sys

from settlement_worker.piece_remit import run, send, store


def reading(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="piece_remit")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="lines for the slips that have none")
    one.add_argument("--day", required=True)
    one.add_argument("--pay", required=True, help="the store of the piece bonus")
    sub.add_parser("send", help="send the open lines").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        out.write("%d lines\n" % len(run.run(conn, reading(args.pay), args.day)))
    else:
        out.write("%d files\n" % send.send(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
