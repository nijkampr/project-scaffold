"""python3 -m checkout_api.bill_orders --store FILE price --day 2026-01-31"""
import argparse
import sys

from checkout_api.bill_orders import price, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="bill_orders")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("price", help="the prices of what is delivered on a day").add_argument("--day", required=True)
    args = parser.parse_args(argv)
    conn = store.connect(args.store)
    out.write("%d lines\n" % len(price.run(conn, args.day)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
