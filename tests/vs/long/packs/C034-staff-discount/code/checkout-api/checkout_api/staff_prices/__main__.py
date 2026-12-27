"""python3 -m checkout_api.staff_prices --store FILE price --list STAFF_LIST_FILE --order '{"order": "TC20000001", ...}'"""
import argparse
import json
import sys

from checkout_api.staff_list import store as list_store
from checkout_api.staff_prices import price, store


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="staff_prices")
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("price", help="one order, as the checkout sends it")
    one.add_argument("--list", required=True, help="the store of the staff list")
    one.add_argument("--order", required=True)
    args = parser.parse_args(argv)
    conn, people = store.connect(args.store), list_store.connect(args.list)
    out.write("%d lines\n" % len(price.price(conn, people, json.loads(args.order))))
    conn.close()
    people.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
