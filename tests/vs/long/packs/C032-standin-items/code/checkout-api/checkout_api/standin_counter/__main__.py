"""python3 -m checkout_api.standin_counter --store FILE settle --order PO1 --day 2026-01-31"""
import argparse
import json
import sys

from checkout_api.standin_counter import counter, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="standin_counter")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("settle", help="what the stand-ins of a pickup order cost")
    one.add_argument("--order", required=True)
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d cents\n" % counter.settle(conn, args.order, args.day))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
