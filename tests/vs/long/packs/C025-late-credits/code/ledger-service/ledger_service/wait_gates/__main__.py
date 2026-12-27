"""python3 -m ledger_service.wait_gates --store FILE run --day 2026-01-31"""
import argparse
import json
import os
import sys

from ledger_service.wait_gates import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="wait_gates")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="count the days before").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d counted\n" % count.run(conn, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
