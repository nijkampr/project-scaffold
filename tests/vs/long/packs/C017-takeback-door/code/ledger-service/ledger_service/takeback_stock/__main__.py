"""python3 -m ledger_service.takeback_stock --store FILE sort --day 2026-01-31"""
import argparse
import sys

from ledger_service.takeback_stock import sort, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="takeback_stock")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("sort", help="the evening's scans").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    if args.command == "sort":
        out.write("%d moves\n" % len(sort.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
