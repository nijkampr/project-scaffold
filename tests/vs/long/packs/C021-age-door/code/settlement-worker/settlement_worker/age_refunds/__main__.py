"""python3 -m settlement_worker.age_refunds --store FILE run --day 2026-01-31 --door FILE | send --day 2026-01-31"""
import argparse
import sqlite3
import sys

from settlement_worker.age_refunds import run, send, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="age_refunds")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("run", help="a refund for each refused drop of before a day")
    one.add_argument("--day", required=True)
    one.add_argument("--door", required=True)
    one = sub.add_parser("send", help="the transfer of a Monday")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "run":
        door = sqlite3.connect(args.door)
        door.row_factory = sqlite3.Row
        out.write("%d refunds\n" % len(run.run(conn, door, args.day)))
        door.close()
    else:
        out.write("%d sent\n" % len(send.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
