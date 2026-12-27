"""python3 -m ledger_service.fuel_litres --store PATH count --day YYYY-MM-DD"""
import argparse
import logging
import sys

from . import count, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(description="the litres of each van")
    parser.add_argument("--store", required=True, help="the store of the module")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("count")
    one.add_argument("--day", required=True)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    conn = store.connect(args.store)
    try:
        out.write("%d totals\n" % len(count.count(conn, args.day)))
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
